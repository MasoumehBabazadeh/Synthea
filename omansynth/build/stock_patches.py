"""Structural Oman patches to upstream cardiometabolic modules.

These go beyond simple probability scaling: the upstream US onset logic
(race-specific lifetime risk + Gaussian onset age) is replaced by an
age/sex-specific onset curve fitted to Oman STEPS 2025, and an explicit
*undiagnosed* phase is inserted before diagnosis so that the EHR shows the
Omani awareness gap while the ground-truth file keeps the true status.
"""
from __future__ import annotations

import copy
from typing import Any

from .patching import op_redirect, op_thin, validate_module
from .templates import _detection_block, _onset_block, _parse_rule, _age_of

Json = dict[str, Any]


def _shift(onset: Json, offset: float) -> Json:
    """Express absolute onset ages relative to a module that starts at `offset`."""
    def sh(spec):
        ages = [max(0.0, a - offset) for a in spec["ages"]]
        return dict(spec, ages=ages)
    out = sh(onset)
    if "by_population" in onset:
        out["by_population"] = {k: sh(v) for k, v in onset["by_population"].items()}
    return out


def patch_hypertension(module: Json, p: Json, factor: float = 1.0) -> Json:
    m = copy.deepcopy(module)
    st = m["states"]
    # 1) Oman onset: replace race-based base probability + Gaussian onset age
    sel = "Oman_HTN_Onset_Selection"
    block = _onset_block("Oman_HTN", p["onset"], factor, "Onset_Hypertension", st)
    # band delays end at onset; the remainder never develops primary HTN but stays
    # in the yearly loop so secondary HTN (e.g. from diabetes) can still occur
    for br in block["complex_transition"]:
        for d in br["distributions"]:
            if d["transition"] == "Terminal":
                d["transition"] = "Unlikely Onset"
    st[sel] = dict({"type": "Simple", "remarks": [
        "Oman: age/sex-specific onset fitted to STEPS 2025 (raised BP, on medication or "
        "previously diagnosed)."]}, **block)
    op_redirect(m, state="Initial", old="Assign Hypertension Base Probability", new=sel)
    # 2) Undiagnosed phase between true onset and diagnosis
    entry = _detection_block("Oman_HTN", p["diagnosis"], "Hypertension_Screening_Reason", st)
    op_redirect(m, state="Check for Exclusions", old="Hypertension_Screening_Reason", new=entry)
    # drop now-unreachable upstream race branches (keeps the module tidy)
    for name in ("Assign Hypertension Base Probability", "White", "Black", "All Others",
                 "White Male", "White Female"):
        st.pop(name, None)
    _prune_unreachable(m)
    validate_module(m)
    return m


def patch_diabetes(module: Json, p: Json, factor: float = 1.0) -> Json:
    m = copy.deepcopy(module)
    st = m["states"]
    dm = _shift(p["onset"], 18.0)
    pre = _shift(p["prediabetes_onset"], 18.0)
    dm_block = _onset_block("Oman_DM", dm, factor, "Onset_Prediabetes_Towards_Diabetes", st)
    pre_block = _onset_block("Oman_PreDM", pre, 1.0, "Onset_Prediabetes", st)
    # merge: for each sex branch, distributions = DM bands + PreDM bands + remainder
    merged = []
    for b_dm in dm_block["complex_transition"]:
        b_pre = next(b for b in pre_block["complex_transition"]
                     if b["condition"] == b_dm["condition"]) if any(
            b["condition"] == b_dm["condition"] for b in pre_block["complex_transition"]) else \
            next(b for b in pre_block["complex_transition"]
                 if b["condition"].get("condition_type") == "Gender"
                 and _gender(b["condition"]) == _gender(b_dm["condition"]))
        dists = [d for d in b_dm["distributions"] if d["transition"] != "Terminal"]
        dists += [d for d in b_pre["distributions"] if d["transition"] != "Terminal"]
        total = sum(d["distribution"] for d in dists)
        if total > 1:
            raise ValueError("diabetes + prediabetes lifetime probability exceeds 1")
        dists.append({"transition": "No_Diabetes", "distribution": round(1 - total, 8)})
        merged.append({"condition": b_dm["condition"], "distributions": dists})
    st["Non_Veteran_Diabetes_Prevalence"] = {
        "type": "Simple", "remarks": [
            "Oman: lifetime diabetes / prediabetes onset by age & sex fitted to STEPS 2025 "
            "(FBG>=7.0 or treated or diagnosed; IFG 6.1-6.9 mmol/L)."],
        "complex_transition": merged}
    st["Age_Guard"]["conditional_transition"] = [{"transition": "Non_Veteran_Diabetes_Prevalence"}]
    st.pop("Veteran_Diabetes_Prevalence", None)
    _prune_unreachable(m)
    validate_module(m)
    return m


def _gender(cond: Json) -> str | None:
    if cond.get("condition_type") == "Gender":
        return cond["gender"]
    for c in cond.get("conditions", []):
        if c.get("condition_type") == "Gender":
            return c["gender"]
    return None


def patch_diabetes_care(module: Json, p: Json) -> Json:
    """Insert a detection gate at the wellness review (undiagnosed diabetes)."""
    m = copy.deepcopy(module)
    st = m["states"]

    def gate(rules: Json, name: str, female: Json | None = None) -> None:
        branches = []
        for rule, prob in sorted((female or {}).items(), key=lambda kv: _age_of(kv[0])):
            op, age = _parse_rule(rule)
            branches.append({"condition": {"condition_type": "And", "conditions": [
                {"condition_type": "Gender", "gender": "F"},
                {"condition_type": "Age", "operator": op, "quantity": age, "unit": "years"}]},
                "distributions": [
                    {"transition": "Oman_DM_Mark_Detected", "distribution": prob},
                    {"transition": "End_Wellness_Encounter", "distribution": round(1 - prob, 8)}]})
        for rule, prob in sorted(rules.items(), key=lambda kv: _age_of(kv[0])):
            op, age = _parse_rule(rule)
            branches.append({"condition": {"condition_type": "Age", "operator": op,
                                           "quantity": age, "unit": "years"},
                             "distributions": [
                                 {"transition": "Oman_DM_Mark_Detected", "distribution": prob},
                                 {"transition": "End_Wellness_Encounter",
                                  "distribution": round(1 - prob, 8)}]})
        branches.append({"distributions": [{"transition": "End_Wellness_Encounter",
                                            "distribution": 1.0}]})
        st[name] = {"type": "Simple", "complex_transition": branches,
                    "remarks": ["Oman undiagnosed-diabetes gate (STEPS 2025 awareness)."]}

    gate(p["diagnosis"]["per_review"], "Oman_DM_Detection",
         p["diagnosis"].get("per_review_female"))
    gate(p["diagnosis"]["prediabetes_per_review"], "Oman_PreDM_Detection")
    st["Oman_DM_Mark_Detected"] = {"type": "SetAttribute", "attribute": "oman_dm_detected",
                                   "value": True, "direct_transition": "Record_HA1C"}
    attr = lambda a: {"condition_type": "Attribute", "attribute": a, "operator": "is not nil"}
    st["Check_Diabetes"] = {"type": "Simple", "conditional_transition": [
        {"condition": attr("oman_dm_detected"), "transition": "Record_HA1C"},
        {"condition": attr("diabetes"), "transition": "Oman_DM_Detection"},
        {"condition": attr("prediabetes"), "transition": "Oman_PreDM_Detection"},
        {"transition": "End_Wellness_Encounter"}]}
    validate_module(m)
    return m


def patch_cvd(modules: dict[str, Json], mult: Json) -> None:
    targets = {"myocardial_infarction": ("MI_Onset", ["Chance_of_MI"]),
               "stable_ischemic_heart_disease": ("IHD_Start", ["Chance_of_IHD"]),
               "stroke": ("Stroke", ["Chance_of_Stroke"]),
               "atrial_fibrillation": ("Diagnosis", ["Chance_of_AFib"])}
    for name, (to, states) in targets.items():
        k = float(mult.get(name, 1.0))
        if k < 1.0:
            op_thin(modules[name], to=to, factor=k, states=states,
                    gate_name=f"Oman_Risk_Gate_{to}")
            validate_module(modules[name])


def lifestyle_module(p: Json) -> Json:
    """Override Synthea's US smoking / alcohol-dependence draws (hard-coded in
    LifecycleModule) with Oman STEPS 2025 sex-specific rates."""
    sm, alc = p["start_probability_at_16"], p["alcohol_dependence_probability"]
    st = {
        "Initial": {"type": "Initial", "direct_transition": "Wait_Until_16"},
        "Wait_Until_16": {"type": "Delay", "exact": {"quantity": 16 * 365 + 10, "unit": "days"},
                          "complex_transition": [
                              {"condition": {"condition_type": "Gender", "gender": "M"},
                               "distributions": [{"transition": "Smoker", "distribution": sm["male"]},
                                                 {"transition": "Non_Smoker",
                                                  "distribution": round(1 - sm["male"], 6)}]},
                              {"distributions": [{"transition": "Smoker", "distribution": sm["female"]},
                                                 {"transition": "Non_Smoker",
                                                  "distribution": round(1 - sm["female"], 6)}]}]},
        "Smoker": {"type": "SetAttribute", "attribute": "smoker", "value": True,
                   "direct_transition": "Wait_Until_25"},
        "Non_Smoker": {"type": "SetAttribute", "attribute": "smoker", "value": False,
                       "direct_transition": "Wait_Until_25"},
        "Wait_Until_25": {"type": "Delay", "exact": {"quantity": 9 * 365 + 10, "unit": "days"},
                          "distributed_transition": [
                              {"transition": "Alcohol_Dependent", "distribution": alc},
                              {"transition": "Not_Alcohol_Dependent",
                               "distribution": round(1 - alc, 6)}]},
        "Alcohol_Dependent": {"type": "SetAttribute", "attribute": "alcoholic", "value": True,
                              "direct_transition": "Terminal"},
        "Not_Alcohol_Dependent": {"type": "SetAttribute", "attribute": "alcoholic", "value": False,
                                  "direct_transition": "Terminal"},
        "Terminal": {"type": "Terminal"},
    }
    return {"name": "Oman Lifestyle (tobacco & alcohol, STEPS 2025)", "gmf_version": 2,
            "remarks": ["Overrides US smoking (age 16) and alcohol-dependence (age 25) draws."],
            "states": st}


def body_weight_module(p: Json) -> Json:
    """Person-specific multiplicative weight shocks at ages 20 and 35.

    Synthea gives every adult the same uniform yearly weight gain, producing an
    unrealistically narrow BMI distribution.  Each person here receives a
    sex-specific Gaussian relative weight change at 20 and at 35 (women's
    second shock includes post-partum weight retention), applied once to the
    Weight vital sign through a CQL expression; Synthea's yearly gain then
    continues from the new weight.
    """
    sh = p["weight_shock_fraction"]
    st = {"Initial": {"type": "Initial", "direct_transition": "Wait_Until_20"},
          "Terminal": {"type": "Terminal"}}
    stages = [("20", 20, "Wait_Until_35"), ("35", 15, "Terminal")]
    for stage, years, nxt in stages:
        st[f"Wait_Until_{stage}"] = {
            "type": "Delay", "exact": {"quantity": years, "unit": "years"},
            "conditional_transition": [
                {"condition": {"condition_type": "Gender", "gender": "M"},
                 "transition": f"Shock_{stage}_M"},
                {"transition": f"Shock_{stage}_F"}]}
        for sex, tag in (("M", "male"), ("F", "female")):
            g = sh[f"age_{stage}"][tag]
            st[f"Shock_{stage}_{sex}"] = {
                "type": "SetAttribute", "attribute": "oman_weight_shock",
                "distribution": {"kind": "GAUSSIAN",
                                 "parameters": {"mean": g["mean"], "standardDeviation": g["sd"]}},
                "direct_transition": f"Apply_{stage}"}
        # Reject extreme shock draws at their source and update BMI immediately.
        change = "#{Weight} * (1.0 + #{oman_weight_shock})"
        bmi = "10000.0 / (#{Height} * #{Height})"
        st[f"Apply_{stage}"] = {
            "type": "VitalSign", "vital_sign": "Weight", "unit": "kg",
            "expression": (f"if ({change} * {bmi} >= 13.0 and {change} * {bmi} <= 70.0) "
                           f"then {change} else #{{Weight}}"),
            "direct_transition": f"Update_BMI_{stage}"}
        st[f"Update_BMI_{stage}"] = {
            "type": "VitalSign", "vital_sign": "BMI", "unit": "kg/m2",
            "expression": "#{Weight} * " + bmi, "direct_transition": nxt}
    return {"name": "Oman Body Weight (person-specific adult weight change)", "gmf_version": 2,
            "remarks": ["Widens the adult BMI distribution to match STEPS 2025."],
            "states": st}


def _prune_unreachable(m: Json) -> None:
    st = m["states"]
    seen, todo = set(), ["Initial"]
    while todo:
        n = todo.pop()
        if n in seen or n not in st:
            continue
        seen.add(n)
        s = st[n]
        nxt = [s.get("direct_transition")]
        for key in ("conditional_transition", "complex_transition"):
            for br in s.get(key, []):
                nxt.append(br.get("transition"))
                nxt += [d["transition"] for d in br.get("distributions", [])]
        nxt += [d["transition"] for d in s.get("distributed_transition", [])]
        if s.get("type") == "CallSubmodule":
            pass
        todo += [x for x in nxt if x]
    for n in list(st):
        if n not in seen and st[n].get("type") != "Terminal":
            st.pop(n)
