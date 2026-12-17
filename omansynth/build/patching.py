"""Declarative patch operations for Synthea Generic Module Framework (GMF) JSON.

Every Oman-specific change to an upstream module is expressed as one of the
operations below, listed in ``config/epidemiology/module_tuning.yaml``.  This
keeps the upstream modules untouched and makes each change auditable.

Operations
----------
scale       multiply the probability of transitions *into* given target states
            (distributed or complex transitions) by ``factor``; the residual
            probability is re-balanced onto the sibling transitions.
thin        multiply the probability of reaching a target state by ``factor``
            (<= 1) by inserting a Bernoulli gate state.  Works for attribute-
            driven probabilities (e.g. ``mi_risk``) that cannot be rescaled.
set         set the numeric distribution of the transition from ``state`` to
            ``to`` (optionally within the complex branch matching ``when``).
set_state   replace / add a whole state (JSON given inline in YAML).
redirect    point every transition from ``state`` that goes to ``old`` at ``new``.
disable     replace the whole module with a no-op (Initial -> Terminal).
"""
from __future__ import annotations

import copy
from typing import Any, Iterable

Json = dict[str, Any]


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _transition_lists(state: Json) -> Iterable[list[Json]]:
    """Yield every list of {transition, distribution} dicts inside a state."""
    if "distributed_transition" in state:
        yield state["distributed_transition"]
    for branch in state.get("complex_transition", []):
        if "distributions" in branch:
            yield branch["distributions"]
    for branch in state.get("lookup_table_transition", []) or []:
        pass  # lookup tables are CSV-driven; not patched


def _is_number(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _rebalance(dist: list[Json], targets: set[str], factor: float, cap: float = 0.999) -> bool:
    """Scale numeric probabilities to `targets`; keep the list summing as before."""
    numeric = [d for d in dist if _is_number(d["distribution"])]
    if not numeric:
        return False
    hit = [d for d in numeric if d["transition"] in targets]
    if not hit:
        return False
    total = sum(d["distribution"] for d in numeric)
    old_hit = sum(d["distribution"] for d in hit)
    new_hit = min(old_hit * factor, cap * total)
    k = new_hit / old_hit if old_hit > 0 else 0.0
    rest = [d for d in numeric if d["transition"] not in targets]
    old_rest = total - old_hit
    if not rest:
        # nothing to rebalance against (e.g. a list whose remainder is implicit)
        for d in hit:
            d["distribution"] = d["distribution"] * k
        return True
    for d in hit:
        d["distribution"] = round(d["distribution"] * k, 10)
    new_rest = total - new_hit
    for d in rest:
        d["distribution"] = round(d["distribution"] * new_rest / old_rest, 10) if old_rest > 0 \
            else round(new_rest / len(rest), 10)
    return True


def _matches(branch: Json, when: Json | None) -> bool:
    if when is None:
        return True
    cond = branch.get("condition", {})
    return all(cond.get(k) == v for k, v in when.items())


# --------------------------------------------------------------------------- #
# Operations
# --------------------------------------------------------------------------- #
def op_scale(module: Json, *, to: list[str] | str, factor: float,
             states: list[str] | None = None, when: Json | None = None) -> int:
    targets = {to} if isinstance(to, str) else set(to)
    n = 0
    for name, st in module["states"].items():
        if states and name not in states:
            continue
        if "distributed_transition" in st and when is None:
            n += _rebalance(st["distributed_transition"], targets, factor)
        for branch in st.get("complex_transition", []):
            if "distributions" in branch and _matches(branch, when):
                n += _rebalance(branch["distributions"], targets, factor)
    if n == 0:
        raise ValueError(f"scale: no numeric transition into {sorted(targets)} found")
    return n


def op_thin(module: Json, *, to: str, factor: float, gate_name: str | None = None,
            fallback: str | None = None, states: list[str] | None = None) -> int:
    """Insert `gate` so that P(reach `to`) is multiplied by `factor`.

    The gate's failure branch returns to the state the transition came from
    (typically a Delay loop), or to `fallback` if given.
    """
    if not 0 <= factor <= 1:
        raise ValueError("thin factor must be within [0, 1]; use 'scale' for > 1")
    n = 0
    for name, st in list(module["states"].items()):
        if states and name not in states:
            continue
        lists = list(_transition_lists(st))
        if st.get("lookup_table_transition"):
            lists.append(st["lookup_table_transition"])
        if st.get("direct_transition") == to:
            lists.append(None)  # handled below
        for dist in lists:
            entries = [{"transition": st["direct_transition"]}] if dist is None else \
                [d for d in dist if d["transition"] == to]
            for d in entries:
                gate = gate_name or f"Oman_Gate_{to}_from_{name}".replace(" ", "_")
                module["states"][gate] = {
                    "type": "Simple",
                    "remarks": [f"Oman calibration gate: multiplies P({to}) by {factor}"],
                    "distributed_transition": [
                        {"transition": to, "distribution": round(factor, 8)},
                        {"transition": fallback or name, "distribution": round(1 - factor, 8)},
                    ],
                }
                if dist is None:
                    st["direct_transition"] = gate
                else:
                    d["transition"] = gate
                n += 1
    if n == 0:
        raise ValueError(f"thin: no transition into {to!r} found")
    return n


def op_set(module: Json, *, state: str, to: str, value: float, when: Json | None = None,
           rebalance: bool = True) -> int:
    st = module["states"][state]
    n = 0
    lists = []
    if "distributed_transition" in st and when is None:
        lists.append(st["distributed_transition"])
    for branch in st.get("complex_transition", []):
        if "distributions" in branch and _matches(branch, when):
            lists.append(branch["distributions"])
    for dist in lists:
        for d in dist:
            if d["transition"] == to:
                old = d["distribution"]
                if rebalance and _is_number(old) and old > 0:
                    _rebalance(dist, {to}, value / old)
                    d["distribution"] = round(value, 10)
                else:
                    d["distribution"] = value
                n += 1
    if n == 0:
        raise ValueError(f"set: transition {state} -> {to} not found")
    return n


def op_transfer(module: Json, *, give: str, to: str, factor: float,
                states: list[str] | None = None) -> int:
    """Keep ``factor`` of the probability of ``give`` and give the rest to ``to``; every other
    transition keeps its probability (a change of mix, not of the total)."""
    if not 0 <= factor <= 1:
        raise ValueError("transfer factor must be within [0, 1]")
    n = 0
    for name, st in module["states"].items():
        if states and name not in states:
            continue
        lists = [st["distributed_transition"]] if "distributed_transition" in st else []
        lists += [b["distributions"] for b in st.get("complex_transition", []) if "distributions" in b]
        for dist in lists:
            out = [d for d in dist if d["transition"] == give and _is_number(d["distribution"])]
            take = [d for d in dist if d["transition"] == to and _is_number(d["distribution"])]
            if out and take:
                moved = out[0]["distribution"] * (1 - factor)
                out[0]["distribution"] = round(out[0]["distribution"] - moved, 10)
                take[0]["distribution"] = round(take[0]["distribution"] + moved, 10)
                n += 1
    if n == 0:
        raise ValueError(f"transfer: no state has transitions into both {give!r} and {to!r}")
    return n


def op_scale_field(module: Json, *, state: str, field: str, factor: float) -> int:
    """Multiply a whole-number field of a state (dot-separated path), e.g. the length of a delay."""
    node = module["states"][state]
    keys = field.split(".")
    for k in keys[:-1]:
        node = node[k]
    node[keys[-1]] = max(1, round(node[keys[-1]] * factor))
    return 1


def op_set_state(module: Json, *, state: str, definition: Json) -> int:
    module["states"][state] = copy.deepcopy(definition)
    return 1


def op_set_field(module: Json, *, state: str, field: str, value: Any) -> int:
    """Set a (possibly nested, dot-separated) field of a state."""
    node = module["states"][state]
    keys = field.split(".")
    for k in keys[:-1]:
        node = node[int(k)] if isinstance(node, list) else node.setdefault(k, {})
    last = keys[-1]
    if isinstance(node, list):
        node[int(last)] = value
    else:
        node[last] = value
    return 1


def op_redirect(module: Json, *, state: str, old: str, new: str) -> int:
    st = module["states"][state]
    n = 0
    if st.get("direct_transition") == old:
        st["direct_transition"] = new
        n += 1
    for key in ("conditional_transition", "complex_transition"):
        for br in st.get(key, []):
            if br.get("transition") == old:
                br["transition"] = new
                n += 1
            for d in br.get("distributions", []):
                if d["transition"] == old:
                    d["transition"] = new
                    n += 1
    for d in st.get("distributed_transition", []):
        if d["transition"] == old:
            d["transition"] = new
            n += 1
    if n == 0:
        raise ValueError(f"redirect: {state} has no transition to {old}")
    return n


def disabled_module(name: str, reason: str) -> Json:
    return {"name": name, "remarks": [f"Disabled for Oman: {reason}"],
            "states": {"Initial": {"type": "Initial", "direct_transition": "Terminal"},
                       "Terminal": {"type": "Terminal"}},
            "gmf_version": 2}


OPS = {"scale_field": op_scale_field, "transfer": op_transfer, "scale": op_scale, "thin": op_thin, "set": op_set, "set_state": op_set_state,
       "set_field": op_set_field, "redirect": op_redirect}


TIME_UNITS = {"seconds", "minutes", "hours", "days", "weeks", "months", "years"}


def bound_durations(module: Json) -> list[str]:
    """Give every normally distributed duration that can fall below zero a lower bound.

    Upstream draws some procedure durations and delays from a normal distribution without a
    minimum (transcatheter aortic valve implantation: mean 62 minutes, SD 28). About one draw
    in a hundred is then negative: the procedure ends before it starts, or the next event is
    dated before the previous one. The engine clamps a draw at ``min`` when it is given. The
    bound is a quarter of the mean (D); states where a negative draw is rarer than one in a
    million are left alone. Returns the names of the states that changed.
    """
    changed = []
    for name, state in module.get("states", {}).items():
        dist = state.get("distribution")
        if not isinstance(dist, dict) or dist.get("kind") != "GAUSSIAN" or state.get("unit") not in TIME_UNITS:
            continue
        par = dist.get("parameters", {})
        mean, sd = par.get("mean"), par.get("standardDeviation")
        if "min" in par or not mean or not sd or mean <= 0 or mean / sd > 4.75:
            continue
        par["min"] = round(mean / 4, 4)
        changed.append(name)
    return changed


def apply_ops(module: Json, ops: list[Json]) -> Json:
    module = copy.deepcopy(module)
    for spec in ops:
        spec = dict(spec)
        kind = spec.pop("op")
        for k in ("why", "source", "calibrate"):
            spec.pop(k, None)
        OPS[kind](module, **spec)
    validate_module(module)
    return module


def validate_module(module: Json) -> None:
    """Every transition must point at an existing state; probabilities in [0,1]."""
    names = set(module["states"])
    for name, st in module["states"].items():
        targets = []
        if "direct_transition" in st:
            targets.append(st["direct_transition"])
        for key in ("conditional_transition", "complex_transition"):
            for br in st.get(key, []):
                if "transition" in br:
                    targets.append(br["transition"])
                targets += [d["transition"] for d in br.get("distributions", [])]
        targets += [d["transition"] for d in st.get("distributed_transition", [])]
        targets += [d["transition"] for d in st.get("lookup_table_transition", []) or []]
        for t in targets:
            if t not in names:
                raise ValueError(f"state {name!r} transitions to unknown state {t!r}")
        for dist in _transition_lists(st):
            for d in dist:
                p = d["distribution"]
                if _is_number(p) and not (-1e-9 <= p <= 1 + 1e-9):
                    raise ValueError(f"state {name!r}: probability {p} out of range")
