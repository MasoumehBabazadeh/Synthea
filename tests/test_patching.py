import pytest

from omansynth.build.patching import apply_ops, disabled_module, op_thin, validate_module


def toy():
    return {"name": "toy", "states": {
        "Initial": {"type": "Initial", "distributed_transition": [
            {"transition": "Sick", "distribution": 0.2},
            {"transition": "Terminal", "distribution": 0.8}]},
        "Loop": {"type": "Delay", "exact": {"quantity": 1, "unit": "months"},
                 "distributed_transition": [
                     {"transition": "Sick", "distribution": {"attribute": "risk", "default": 0.1}},
                     {"transition": "Loop", "distribution": 1}]},
        "Sick": {"type": "Simple", "direct_transition": "Terminal"},
        "Terminal": {"type": "Terminal"}}}


def test_scale_rebalances():
    m = apply_ops(toy(), [{"op": "scale", "to": "Sick", "factor": 0.5, "states": ["Initial"]}])
    d = {x["transition"]: x["distribution"] for x in m["states"]["Initial"]["distributed_transition"]}
    assert d["Sick"] == pytest.approx(0.1)
    assert d["Sick"] + d["Terminal"] == pytest.approx(1.0)


def test_thin_inserts_gate_for_attribute_risk():
    m = toy()
    op_thin(m, to="Sick", factor=0.3, states=["Loop"], gate_name="Gate")
    validate_module(m)
    gate = m["states"]["Gate"]["distributed_transition"]
    assert gate[0] == {"transition": "Sick", "distribution": 0.3}
    assert gate[1]["transition"] == "Loop"


def test_validate_rejects_dangling_transition():
    m = toy()
    m["states"]["Sick"]["direct_transition"] = "Nowhere"
    with pytest.raises(ValueError):
        validate_module(m)


def test_disabled_module_is_valid():
    validate_module(disabled_module("x.json", "reason"))


def test_normal_durations_get_a_lower_bound():
    """A normally distributed duration cannot be drawn below zero (a procedure ending before it starts)."""
    from omansynth.build.patching import bound_durations
    module = {"states": {
        "Wide": {"type": "Procedure", "unit": "minutes",
                 "distribution": {"kind": "GAUSSIAN", "parameters": {"mean": 62.4, "standardDeviation": 28.0}}},
        "Narrow": {"type": "Delay", "unit": "days",
                   "distribution": {"kind": "GAUSSIAN", "parameters": {"mean": 100, "standardDeviation": 5}}},
        "Bounded": {"type": "Delay", "unit": "hours",
                    "distribution": {"kind": "GAUSSIAN", "parameters": {"mean": 3, "standardDeviation": 2, "min": 1}}},
        "Score": {"type": "Observation", "unit": "{T-score}",
                  "distribution": {"kind": "GAUSSIAN", "parameters": {"mean": -1, "standardDeviation": 1}}},
        "Flat": {"type": "Delay", "unit": "days",
                 "distribution": {"kind": "UNIFORM", "parameters": {"low": 1, "high": 3}}}}}
    assert bound_durations(module) == ["Wide"]
    assert module["states"]["Wide"]["distribution"]["parameters"]["min"] == 15.6
    assert "min" not in module["states"]["Narrow"]["distribution"]["parameters"]
    assert module["states"]["Bounded"]["distribution"]["parameters"]["min"] == 1
    assert bound_durations(module) == []
