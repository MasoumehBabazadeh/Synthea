"""Generators for Oman-specific GMF modules.

Two families of modules are generated from YAML parameters
(``config/epidemiology/*.yaml``) instead of being hand-written JSON:

* ``chronic_module``  - an age/sex-specific *onset* model calibrated directly
  from target prevalence curves, followed by an explicit *undiagnosed* phase
  (annual detection probability, optionally age dependent), a diagnostic
  encounter, work-up observations, treatment and periodic follow-up.
* ``genotype_module`` - Mendelian recessive / X-linked conditions whose
  genotype is drawn at birth from allele frequencies corrected for the Omani
  inbreeding coefficient F (consanguinity), then detected by newborn /
  premarital screening or clinically.

Every generated module writes two attributes used by the ground-truth exporter:
``<key>`` (true disease present) and ``<key>_dx`` (diagnosis recorded).
"""
from __future__ import annotations

from typing import Any

Json = dict[str, Any]

ENC_PROBLEM = {"system": "SNOMED-CT", "code": "185347001",
               "display": "Encounter for problem (procedure)"}
ENC_FOLLOWUP = {"system": "SNOMED-CT", "code": "390906007",
                "display": "Follow-up encounter (procedure)"}
ENC_SCREEN = {"system": "SNOMED-CT", "code": "410620009",
              "display": "Well child visit (procedure)"}
DISCHARGE_HOME = {"system": "NUBC", "code": "01",
                  "display": "Discharged to home care or self care (routine discharge)"}

RACE_BY_POP = {"omani": "White", "south_asian": "Asian", "african": "Black", "arab_other": "Native"}


# --------------------------------------------------------------------------- #
# Onset distributions from cumulative prevalence
# --------------------------------------------------------------------------- #
def onset_bands(ages: list[float], cumulative: list[float]) -> list[tuple[float, float, float]]:
    """Convert a cumulative-incidence curve into (low_age, high_age, mass) bands.

    ``cumulative[i]`` is the probability of having had onset by ``ages[i]``.
    Negative increments (survey noise / cohort effects) are clipped to 0.
    """
    if len(ages) != len(cumulative):
        raise ValueError("ages and cumulative must have equal length")
    bands, prev_age, prev_c = [], 0.0, 0.0
    for a, c in zip(ages, cumulative):
        mass = max(0.0, c - prev_c)
        if mass > 0 and a > prev_age:
            bands.append((prev_age, a, mass))
        prev_age, prev_c = a, max(prev_c, c)
    return bands


def _band_state(low: float, high: float, nxt: str) -> Json:
    if high - low < 1e-9:
        return {"type": "Simple", "direct_transition": nxt}
    return {"type": "Delay", "range": {"low": low, "high": high, "unit": "years"},
            "direct_transition": nxt}


def _onset_block(key: str, onset: Json, factor: float, nxt: str, states: Json) -> Json:
    """Build Initial -> sex/population-specific band selection -> onset state.

    ``onset`` = {ages: [...], male: [...], female: [...]}
    optional ``by_population: {omani: {...}, south_asian: {...}}`` overrides.
    Returns the transition dict for the Initial state.
    """
    def dist_for(curve_ages, curve, sex_tag, pop_tag):
        bands = onset_bands(curve_ages, [min(0.999, c * factor) for c in curve])
        out, total = [], 0.0
        for lo, hi, m in bands:
            name = f"{key}_Onset_{pop_tag}{sex_tag}_{lo:g}_{hi:g}".replace(".", "p")
            states[name] = _band_state(lo, hi, nxt)
            out.append({"transition": name, "distribution": round(m, 8)})
            total += m
        out.append({"transition": "Terminal", "distribution": round(max(0.0, 1 - total), 8)})
        return out

    branches = []
    # birth-cohort specific curves (e.g. HBV before/after 1990 universal vaccination);
    # evaluated at Initial, i.e. at the person's date of birth
    for i, coh in enumerate(onset.get("cohorts", [])):
        for sex, tag in (("M", "male"), ("F", "female")):
            branches.append({
                "condition": {"condition_type": "And", "conditions": [
                    {"condition_type": "Date", "operator": "<", "year": coh["born_before"]},
                    {"condition_type": "Gender", "gender": sex}]},
                "distributions": dist_for(coh["ages"], coh[tag], sex, f"C{i}_")})
    pops = onset.get("by_population", {})
    for pop, spec in pops.items():
        race = RACE_BY_POP[pop]
        for sex, tag in (("M", "male"), ("F", "female")):
            branches.append({
                "condition": {"condition_type": "And", "conditions": [
                    {"condition_type": "Race", "race": race},
                    {"condition_type": "Gender", "gender": sex}]},
                "distributions": dist_for(spec["ages"], spec[tag], sex, pop[:2].upper() + "_")})
    for sex, tag in (("M", "male"), ("F", "female")):
        branches.append({"condition": {"condition_type": "Gender", "gender": sex},
                         "distributions": dist_for(onset["ages"], onset[tag], sex, "")})
    return {"complex_transition": branches}


def _detection_block(key: str, det: Json, on_detect: str, states: Json) -> str:
    """Undiagnosed phase.  Returns the name of the entry state.

    det = {at_onset: p0, annual: {"<40": p1, ">=40": p2}, never: q}
    - at_onset: probability the disease is recognised at onset (symptomatic)
    - annual:   yearly detection probability while undiagnosed (by age)
    - never:    fraction that remain undiagnosed for life (e.g. silent disease)
    """
    entry = f"{key}_Undiagnosed"
    loop = f"{key}_Undiagnosed_Year"
    check = f"{key}_Annual_Detection"
    p0 = float(det.get("at_onset", 1.0))
    never = float(det.get("never", 0.0))
    states[entry] = {"type": "Simple", "remarks": [
        "Oman undiagnosed-disease model: true disease is present (attribute set) but no "
        "diagnosis is recorded until detected."],
        "distributed_transition": [
            {"transition": on_detect, "distribution": round(p0 * (1 - never), 8)},
            {"transition": f"{key}_Never_Diagnosed" if never > 0 else loop,
             "distribution": round(never, 8)} if never > 0 else None,
            {"transition": loop, "distribution": round((1 - p0) * (1 - never), 8)},
        ]}
    states[entry]["distributed_transition"] = [d for d in states[entry]["distributed_transition"]
                                               if d is not None]
    if never > 0:
        states[f"{key}_Never_Diagnosed"] = {"type": "Terminal"}
    states[loop] = {"type": "Delay", "exact": {"quantity": 1, "unit": "years"},
                    "direct_transition": check}
    branches = []
    # optional sex-specific detection (annual_male / annual_female override annual)
    for sex, sk in (("M", "annual_male"), ("F", "annual_female")):
        for rule, p in sorted((det.get(sk) or {}).items(), key=lambda kv: _age_of(kv[0])):
            op, age = _parse_rule(rule)
            branches.append({"condition": {"condition_type": "And", "conditions": [
                {"condition_type": "Gender", "gender": sex},
                {"condition_type": "Age", "operator": op, "quantity": age, "unit": "years"}]},
                "distributions": [{"transition": on_detect, "distribution": round(p, 8)},
                                  {"transition": loop, "distribution": round(1 - p, 8)}]})
    annual = det.get("annual", {">=0": 0.0})
    for rule, p in sorted(annual.items(), key=lambda kv: _age_of(kv[0])):
        op, age = _parse_rule(rule)
        branches.append({"condition": {"condition_type": "Age", "operator": op,
                                       "quantity": age, "unit": "years"},
                         "distributions": [{"transition": on_detect, "distribution": round(p, 8)},
                                           {"transition": loop, "distribution": round(1 - p, 8)}]})
    branches.append({"distributions": [{"transition": loop, "distribution": 1.0}]})
    states[check] = {"type": "Simple", "complex_transition": branches}
    return entry


def _parse_rule(rule: str) -> tuple[str, float]:
    for op in ("<=", ">=", "<", ">"):
        if rule.startswith(op):
            return op, float(rule[len(op):])
    raise ValueError(f"bad age rule {rule!r}")


def _age_of(rule: str) -> float:
    op, a = _parse_rule(rule)
    return a if op.startswith("<") else 1000 + a


def _code(c: Json) -> Json:
    return {"system": c.get("system", "SNOMED-CT"), "code": str(c["code"]), "display": c["display"]}


# --------------------------------------------------------------------------- #
# Chronic condition module
# --------------------------------------------------------------------------- #
def chronic_module(key: str, spec: Json, factor: float = 1.0) -> Json:
    states: Json = {}
    attr = spec.get("attribute", key)
    name = spec["name"]
    initial = {"type": "Initial", "remarks": spec.get("remarks", [])}
    states["Initial"] = initial
    states["Terminal"] = {"type": "Terminal"}

    onset_state = f"{key}_Onset"
    initial.update(_onset_block(key, spec["onset"], factor, onset_state, states))
    states[onset_state] = {"type": "SetAttribute", "attribute": attr, "value": True,
                           "direct_transition": f"{key}_Check_Detection"}
    det = spec.get("diagnosis", {"at_onset": 1.0})
    dx_enc = f"{key}_Diagnosis_Encounter"
    states[f"{key}_Check_Detection"] = {"type": "Simple",
                                        "direct_transition": _detection_block(key, det, dx_enc,
                                                                              states)}
    reason = f"{attr}_reason"
    cond = spec["condition"]
    states[dx_enc] = {"type": "Encounter", "encounter_class": spec.get("encounter_class",
                                                                        "ambulatory"),
                      "codes": [ENC_PROBLEM], "reason": attr,
                      "direct_transition": f"{key}_Diagnosis"}
    codes = [_code(cond)] + [_code(c) for c in spec.get("alt_codes", [])]
    states[f"{key}_Diagnosis"] = {"type": "ConditionOnset", "assign_to_attribute": attr,
                                  "codes": codes, "direct_transition": f"{key}_Set_Dx"}
    states[f"{key}_Set_Dx"] = {"type": "SetAttribute", "attribute": f"{attr}_dx", "value": True,
                               "direct_transition": f"{key}_Workup_0"}
    # work-up: observations / procedures
    chain = []
    for i, w in enumerate(spec.get("workup", [])):
        sname = f"{key}_Workup_{i}"
        if w["kind"] == "observation":
            chain.append((sname, {"type": "Observation", "category": w.get("category",
                                                                              "laboratory"),
                                  "unit": w["unit"], "codes": [_code(w)],
                                  "range": {"low": w["low"], "high": w["high"]}}))
        elif w["kind"] == "procedure":
            chain.append((sname, {"type": "Procedure", "codes": [_code(w)], "reason": attr,
                                  "duration": {"low": 10, "high": 30, "unit": "minutes"}}))
        elif w["kind"] == "imaging":
            chain.append((sname, {"type": "ImagingStudy", "procedure_code": _code(w["procedure"]),
                                  "series": [{"body_site": _code(w["body_site"]),
                                              "modality": w["modality"],
                                              "instances": [{"title": w["title"],
                                                             "sop_class": w["sop_class"]}]}]}))
    meds = spec.get("treatment", {})
    after_workup = f"{key}_Treatment_Decision"
    if not chain:
        states[f"{key}_Set_Dx"]["direct_transition"] = after_workup
    for i, (sname, st) in enumerate(chain):
        st["direct_transition"] = chain[i + 1][0] if i + 1 < len(chain) else after_workup
        states[sname] = st
    # treatment
    end_dx = f"{key}_End_Diagnosis_Encounter"
    p_treat = float(meds.get("probability", 0.0)) if meds.get("medications") else 0.0
    careplan = spec.get("careplan")
    first_tx = f"{key}_CarePlan" if careplan else (f"{key}_Medication_0" if p_treat else end_dx)
    states[after_workup] = {"type": "Simple", "distributed_transition": [
        {"transition": first_tx, "distribution": round(p_treat if not careplan else 1.0, 8)},
        {"transition": end_dx, "distribution": round(1 - (p_treat if not careplan else 1.0), 8)}]}
    if careplan:
        states[f"{key}_CarePlan"] = {"type": "CarePlanStart", "codes": [_code(careplan["code"])],
                                     "activities": [_code(a) for a in careplan.get("activities",
                                                                                   [])],
                                     "reason": attr,
                                     "distributed_transition": [
                                         {"transition": f"{key}_Medication_0" if p_treat else end_dx,
                                          "distribution": round(p_treat, 8) if p_treat else 1.0},
                                         {"transition": end_dx,
                                          "distribution": round(1 - p_treat, 8)}]
                                     if p_treat else [{"transition": end_dx, "distribution": 1.0}]}
    med_list = meds.get("medications", [])
    for i, m in enumerate(med_list):
        nxt = f"{key}_Medication_{i + 1}" if i + 1 < len(med_list) else end_dx
        states[f"{key}_Medication_{i}"] = {"type": "MedicationOrder", "codes": [_code(m)],
                                           "reason": attr, "chronic": True,
                                           "assign_to_attribute": f"{attr}_med_{i}",
                                           "direct_transition": nxt}
    states[end_dx] = {"type": "EncounterEnd", "discharge_disposition": DISCHARGE_HOME,
                      "direct_transition": f"{key}_Followup_Delay"}
    mort = spec.get("mortality")
    if mort and mort.get("probability", 0) > 0:
        p = float(mort["probability"])
        lo, hi = mort.get("years", [0.5, 5])
        del states[end_dx]["direct_transition"]
        states[end_dx]["distributed_transition"] = [
            {"transition": f"{key}_Death_Delay", "distribution": round(p, 8)},
            {"transition": f"{key}_Followup_Delay", "distribution": round(1 - p, 8)}]
        states[f"{key}_Death_Delay"] = {"type": "Delay",
                                        "range": {"low": lo, "high": hi, "unit": "years"},
                                        "direct_transition": f"{key}_Death"}
        states[f"{key}_Death"] = {"type": "Death", "referenced_by_attribute": attr,
                                  "direct_transition": "Terminal"}
    # follow-up loop
    fu = spec.get("followup", {"months": [6, 12]})
    if fu.get("none"):
        states[f"{key}_Followup_Delay"] = {"type": "Simple", "direct_transition": "Terminal"}
        return _wrap(name, spec, states)
    states[f"{key}_Followup_Delay"] = {"type": "Delay",
                                       "range": {"low": fu["months"][0], "high": fu["months"][1],
                                                 "unit": "months"},
                                       "direct_transition": f"{key}_Followup_Encounter"}
    states[f"{key}_Followup_Encounter"] = {"type": "Encounter", "encounter_class": "ambulatory",
                                           "codes": [ENC_FOLLOWUP], "reason": attr,
                                           "direct_transition": f"{key}_Followup_Obs_0"}
    obs = [w for w in spec.get("workup", []) if w["kind"] == "observation" and w.get("repeat")]
    prev = f"{key}_Followup_Encounter"
    if not obs:
        states[prev]["direct_transition"] = f"{key}_End_Followup"
    for i, w in enumerate(obs):
        nm = f"{key}_Followup_Obs_{i}"
        states[nm] = {"type": "Observation", "category": w.get("category", "laboratory"),
                      "unit": w["unit"], "codes": [_code(w)],
                      "range": {"low": w.get("followup_low", w["low"]),
                                "high": w.get("followup_high", w["high"])},
                      "direct_transition": f"{key}_Followup_Obs_{i + 1}" if i + 1 < len(obs)
                      else f"{key}_End_Followup"}
    resolve = float(fu.get("resolution_probability", 0.0))
    states[f"{key}_End_Followup"] = {"type": "EncounterEnd",
                                     "distributed_transition": [
                                         {"transition": f"{key}_Resolve",
                                          "distribution": round(resolve, 8)},
                                         {"transition": f"{key}_Followup_Delay",
                                          "distribution": round(1 - resolve, 8)}]}
    states[f"{key}_Resolve"] = {"type": "ConditionEnd", "referenced_by_attribute": attr,
                                "direct_transition": "Terminal"}
    return _wrap(name, spec, states)


def _wrap(name: str, spec: Json, states: Json) -> Json:
    return {"name": name, "gmf_version": 2,
            "remarks": spec.get("remarks", []) + [f"Source: {s}" for s in spec.get("sources", [])],
            "states": states}


# --------------------------------------------------------------------------- #
# Genotype module (autosomal recessive / X-linked, consanguinity-adjusted)
# --------------------------------------------------------------------------- #
def genotype_frequencies(q: float, F: float, x_linked: bool = False) -> Json:
    """Genotype frequencies under inbreeding coefficient F.

    Autosomal: P(aa) = q^2 + F p q ; P(Aa) = 2 p q (1 - F) ; P(AA) = p^2 + F p q
    X-linked:  males hemizygous P(a) = q ; females as autosomal.
    """
    p = 1 - q
    fem = {"affected": q * q + F * p * q, "carrier": 2 * p * q * (1 - F)}
    fem["unaffected"] = 1 - fem["affected"] - fem["carrier"]
    if not x_linked:
        return {"M": fem, "F": fem}
    return {"M": {"affected": q, "carrier": 0.0, "unaffected": 1 - q}, "F": fem}


def two_locus_hbb(q_s: float, q_b: float, F: float) -> dict[str, float]:
    """HBB locus with alleles A, S (HbS) and B (beta-thal) under inbreeding F."""
    q_a = 1 - q_s - q_b
    fr = {
        "SS": q_s ** 2 + F * q_s * (1 - q_s),
        "BB": q_b ** 2 + F * q_b * (1 - q_b),
        "SB": 2 * q_s * q_b * (1 - F),
        "AS": 2 * q_a * q_s * (1 - F),
        "AB": 2 * q_a * q_b * (1 - F),
    }
    fr["AA"] = 1 - sum(fr.values())
    return fr
