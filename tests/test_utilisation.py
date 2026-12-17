"""Utilisation targets and the outpatient morbidity module (no engine needed)."""
import csv
from collections import Counter

import pytest

from omansynth.analysis import utilisation
from omansynth.build import morbidity
from omansynth.build.patching import validate_module
from omansynth.paths import CONFIG


def test_targets_follow_the_report():
    t = utilisation.report_targets()
    assert sum(t["visits_per_person"].values()) == pytest.approx(5.1)        # Table 7-1
    assert t["visits_per_person"]["General Practice Clinics"] == pytest.approx(5.1 * 9_544_389 / 16_123_944)
    assert t["births_per_1000"] == 20.8                                       # Table 1-2, Omani
    assert 5 * sum(t["asfr"].values()) == pytest.approx(2.8)                  # total fertility rate
    assert t["asfr"][30] > t["asfr"][25] > t["asfr"][40] > t["asfr"][15]
    # Figure 7-12: 119.2 thousand referrals to ophthalmology
    assert t["referrals_per_person"]["OPHTHALMOLOGY"] == pytest.approx(119_200 * 0.957 / 3_039_349)
    assert t["visits_by_age"][("F", "60+")] == 10.5                           # Table 7-2
    assert t["dialysis_patients_per_100k"] == pytest.approx(2842 * 0.957 / 3_039_349 * 1e5)


def test_rates_are_put_on_an_omani_basis():
    factor = morbidity.nationality_factor()
    assert len(factor) == 16 and all(v > 1 for v in factor.values())
    # Few non-Omani children, many non-Omani men of working age.
    assert factor[("M", "0-4")] < 1.25 < 2.5 < factor[("M", "30-39")]
    rates = morbidity.report_rates()
    people = Counter()
    for r in morbidity._rows("context-other-providers/t1-3_population_age_sex.csv"):
        sex = {"males_no": "M", "females_no": "F"}.get(r["measure"])
        if sex and r["age_group"] != "Total" and r["population"] == "Omani population":
            people[(sex, morbidity.band_of(int(r["age_group"].split("-")[0].rstrip("+"))))] += float(r["value"])
    total = sum(v * people[(s, b)] for (row, s, b), v in rates.items() if row.startswith("Total"))
    # Table 9-1: 8,029,972 classified episodes; Omanis make 95.7% of visits (Table 7-1).
    assert total == pytest.approx(8_029_972 * 0.957, rel=0.02)


def test_module_adds_only_what_is_missing():
    spec = morbidity.load_spec()
    report = morbidity.report_rates()
    nothing = morbidity.added_rates({})
    assert all(v >= 0 for v in nothing.values())
    row = "Upper respiratory infections"
    covered = {k: report[k] for k in report if k[0] == row}
    assert all(v == 0 for k, v in morbidity.added_rates(covered).items() if k[0] == row)
    half = morbidity.added_rates({k: v / 2 for k, v in covered.items()})
    assert half[(row, "F", "0-4")] == pytest.approx(report[(row, "F", "0-4")] / 2)
    assert {r["row"] for r in spec["rows"]} <= {k[0] for k in report}


def _age_limits(state):
    """[from, to) a gate lets through, from its first conditional transition."""
    low, high = 0, 200
    first = state["conditional_transition"][0]
    if first.get("transition") != "Wait":
        return low, high
    cond = first["condition"]
    for c in cond.get("conditions", [cond]):
        if c["condition_type"] == "Age":
            low, high = (c["quantity"], high) if c["operator"] == "<" else (low, c["quantity"])
    return low, high


def _onset(states, name):
    """The diagnosis code a draw leads to, and the ages at which it is given."""
    low, high = 0, 200
    if name.startswith("Gate_"):
        low, high = _age_limits(states[name])
        name = states[name]["conditional_transition"][-1]["transition"]
    return states[name]["codes"][0]["code"], low, high


def test_modules_are_valid_and_bounded():
    modules = morbidity.morbidity_modules({"outpatient_non_curative": 0.2}, {})
    for module in modules.values():
        validate_module(module)
    states = modules[morbidity.MODULE]["states"]
    draw = states["Draw"]["complex_transition"]
    assert len(draw) == 16
    for branch in draw:
        total = sum(d["distribution"] for d in branch["distributions"])
        assert total == pytest.approx(1.0, abs=1e-6)
        assert branch["distributions"][-1]["transition"] == "Wait"
        assert all(d["transition"] in states for d in branch["distributions"])
    # Switched off, the module does nothing.
    off = morbidity.morbidity_module({"outpatient_morbidity": 0.0, "outpatient_non_curative": 0.2}, {})
    assert all(len(b["distributions"]) == 1 for b in off["states"]["Draw"]["complex_transition"])
    # The next draw comes one period after the last, with or without an episode.
    period = states["Wait"]["exact"]["quantity"]
    for d in morbidity.load_spec()["settings"]["recover_days"]:
        assert states[f"Recover_{d}"]["exact"]["quantity"] + states[f"Rest_{d}"]["exact"]["quantity"] == period


def test_diagnoses_respect_age_sex_and_pregnancy():
    spec = morbidity.load_spec()
    allowed = {}
    for row in spec["rows"]:
        for c in row["concepts"]:
            allowed.setdefault(c["code"], []).append(tuple(c["ages"]))
    states = morbidity.morbidity_module({}, {})["states"]
    bands = [(sex, start, min(end, morbidity.OLDEST)) for sex in "MF" for _, start, end in morbidity.BANDS]
    seen = set()
    for (sex, start, end), branch in zip(bands, states["Draw"]["complex_transition"]):
        for d in branch["distributions"][:-1]:
            code, low, high = _onset(states, d["transition"])
            low, high = max(low, start), min(high, end)
            assert low < high, (d["transition"], start, end)
            # every age at which the diagnosis can be given lies inside one of its ranges
            assert any(a <= low and high <= b for a, b in allowed[code]), (code, low, high, allowed[code])
            seen.add((code, sex))
    menstrual = {"266599000", "80182007", "386692008", "14302001"}
    assert not any((code, "M") in seen for code in menstrual | {"198130006", "76742009"})
    for name, st in states.items():       # not during pregnancy
        if name.startswith("Gate_") and _onset(states, name)[0] in menstrual:
            assert "pregnant" in str(st["conditional_transition"][0]["condition"]), name
    # A long-term problem that is open does not start again, and is not closed after the visit.
    gate = states["Gate_Hearing_loss_disorder_Clinic"]
    assert "Active Condition" in str(gate["conditional_transition"][0]["condition"])
    assert states["Visit_Hearing_loss_disorder_Clinic"]["direct_transition"] == "End_Open"
    assert states["Visit_Upper_respiratory_infection_disorder_Clinic"]["direct_transition"] == "End_Acute"


def test_rates_survive_the_age_limits():
    """Inside a band the chance per draw, times the share of the band a gate lets through, is
    the rate to add for every row with a possible diagnosis."""
    spec = morbidity.load_spec()
    states = morbidity.morbidity_module({}, {})["states"]
    rates = morbidity.added_rates({})
    names = [b for b, _, _ in morbidity.BANDS]
    for sex, band in (("F", "10-19"), ("M", "0-4"), ("F", "50-59")):
        _, start, end = morbidity.BANDS[names.index(band)]
        branch = states["Draw"]["complex_transition"]["MF".index(sex) * 8 + names.index(band)]
        got = 0.0
        for d in branch["distributions"][:-1]:
            _, low, high = _onset(states, d["transition"])
            got += d["distribution"] * (min(high, end) - max(low, start)) / (end - start)
        want = sum(rates.get((row["row"], sex, band), 0.0) for row in spec["rows"]
                   if any(morbidity._overlap(c["ages"], start, end) > 0 for c in row["concepts"]))
        assert got * spec["settings"]["draws_per_year"] == pytest.approx(want, rel=1e-3)


def test_referrals():
    spec = morbidity.load_spec()
    ref = spec["settings"]["referral"]
    states = morbidity.morbidity_module({}, {})["states"]
    # Only diagnoses with a specialist clinic are referred, and never all of them.
    owners = morbidity._owners()
    for name, st in states.items():
        if name.startswith("Onset_") and name.endswith("_Referred"):
            assert st["codes"][0]["code"] in owners and st["assign_to_attribute"] == "outpatient_referral"
    hi = morbidity.morbidity_module({"referral_orthopaedics": 100.0}, {})["states"]
    def lanes(states, slug):
        out = {}
        for d in states["Draw"]["complex_transition"][4]["distributions"]:      # men 30-39
            if slug in d["transition"]:
                out[d["transition"].rsplit("_", 1)[-1]] = d["distribution"]
        return out
    share = lambda x: x["Referred"] / (x["Referred"] + x["Clinic"])
    assert share(lanes(states, "Low_back_pain")) == pytest.approx(ref["share"], rel=1e-3)
    assert share(lanes(hi, "Low_back_pain")) == pytest.approx(ref["max_share"], rel=1e-3)
    # Specialist visits per referral follow the fitted mean.
    for mean in (1.0, 2.5, 4.0):
        plan = morbidity.morbidity_module({"followup_ent": mean}, {})["states"]["Plan_ent"]
        got = sum(int(d["transition"].split("_")[1]) * d["distribution"] for d in plan["distributed_transition"])
        assert got == pytest.approx(mean, abs=0.05)
    # The referral module: one new-patient visit, then follow-ups, both of the reason's clinic.
    module = morbidity.morbidity_modules({}, {})[morbidity.REFERRAL_MODULE]["states"]
    assert module["New_Visit"]["codes"][0]["code"] == ref["new_visit"]["code"]
    assert module["Follow_Up"]["reason"] == module["New_Visit"]["reason"] == "outpatient_referral"
    with open(CONFIG / "care_routing" / "encounters.csv", newline="", encoding="utf8") as fh:
        rules = {(r["class"], r["code"]): r["service"] for r in csv.DictReader(fh)}
    for kind in ("new_visit", "follow_up"):
        assert rules[(ref[kind]["class"], ref[kind]["code"])] == "@specialist"


def test_longer_problems_are_closed_by_the_course_module():
    spec = morbidity.load_spec()
    module = morbidity.morbidity_modules({}, {})[morbidity.COURSE_MODULE]["states"]
    closed = {st["codes"][0]["code"] for st in module.values() if st["type"] == "ConditionEnd"}
    days = {c["code"] for row in spec["rows"] for c in row["concepts"] if "days" in c}
    chronic = {c["code"] for row in spec["rows"] for c in row["concepts"] if c.get("chronic")}
    assert closed == days and not closed & chronic
    acne = module["Chance_Acne_vulgaris_disorder"]["distributed_transition"][0]["distribution"]
    assert acne == pytest.approx(7 / 315, rel=1e-3)        # mean of 90 to 540 days


def test_transfer_keeps_the_total():
    from omansynth.build.patching import op_transfer
    module = {"states": {"A": {"distributed_transition": [
        {"transition": "x", "distribution": 0.2}, {"transition": "y", "distribution": 0.3},
        {"transition": "z", "distribution": 0.5}]}}}
    assert op_transfer(module, give="x", to="y", factor=0.25) == 1
    got = {d["transition"]: d["distribution"] for d in module["states"]["A"]["distributed_transition"]}
    assert got == pytest.approx({"x": 0.05, "y": 0.45, "z": 0.5})


def test_every_added_diagnosis_has_a_clinic():
    with open(CONFIG / "care_routing" / "conditions.csv", newline="", encoding="utf8") as fh:
        routed = {r["code"]: r for r in csv.DictReader(fh)}
    for row in morbidity.load_spec()["rows"]:
        for concept in row["concepts"]:
            assert concept["code"] in routed, concept
            assert routed[concept["code"]]["chronic"] == "false", concept   # episodes, no care team
            if "refer" in concept:                                          # a clinic to refer to
                assert routed[concept["code"]]["phc_management"] == "referral", concept


def test_tuned_modules_for_births_dialysis_and_transplants(tmp_path):
    import json
    from omansynth.build.modules import build_modules
    try:
        build_modules(tmp_path, factors={"fertility_25": 0.5, "end_stage_kidney": 0.5, "birth_spacing_review": 2.0})
    except FileNotFoundError:
        pytest.skip("upstream modules not available")
    def states(name):
        return json.loads((tmp_path / name).read_text(encoding="utf8"))["states"]
    # Births: the chance that a conception goes on depends on the age of the mother.
    repro = states("female_reproduction.json")
    gate = repro["Oman_Fertility_Age"]["conditional_transition"]
    assert [c["transition"] for c in gate][:2] == ["Oman_Fertility_15", "Oman_Fertility_20"]
    def chance(band):
        return {d["transition"]: d["distribution"] for d in
                repro[f"Oman_Fertility_{band}"]["distributed_transition"]}["Become_Pregnant"]
    assert chance(25) == pytest.approx(0.95 * 0.5) and chance(45) < chance(40) < chance(30)
    # Dialysis: a session every 62 hours (59 after a session of 2 to 4 hours), end-stage only.
    assert states("dialysis.json")["3 day delay"]["exact"] == {"quantity": 59, "unit": "hours"}
    # Stage 4 to end-stage disease is fitted; a tenth of end-stage patients get a transplant.
    step = [b for b in states("chronic_kidney_disease.json")["Nephropathy_Progression"]["complex_transition"]
            if "Expected_Lifespan_for_ESRD" in str(b)][0]["distributions"]
    assert {d["transition"]: d["distribution"] for d in step}["Expected_Lifespan_for_ESRD"] == pytest.approx(0.005)
    guard = states("kidney_transplant.json")["Wait Until Kidney Required"]
    assert guard["allow"]["value"] == 5
    assert {d["transition"]: d["distribution"] for d in guard["distributed_transition"]} == \
        {"Wait for Consultation": 0.10, "Oman_No_Transplant": 0.90}
    # Kidney-disease symptoms stay below the score that sends a patient to urgent care weekly.
    ckd = states("chronic_kidney_disease.json")
    tops = [st["range"]["high"] for st in ckd.values() if st["type"] == "Symptom" and "range" in st]
    assert tops and max(tops) <= 45
    assert states("contraceptives.json")["Route_To_Guard"]["exact"]["quantity"] == 24


def test_partial_years_are_compared_on_the_last_complete_year():
    from omansynth.analysis.care_delivery import report_year
    assert report_year("20251231") == 2025
    assert report_year("20261213") == 2025      # the README example: 2026 is not complete
    assert report_year("20240630") == 2023


def test_no_onset_takes_over_an_open_record():
    """An onset is reached only when no record of that code is open.

    The engine returns the open record for a second onset of the same code. A module that then
    closes "its" problem closes the other module's record, possibly before it started.
    """
    from omansynth.build.morbidity import MODULE, morbidity_modules
    states = morbidity_modules()[MODULE]["states"]

    def active(condition):
        if not condition:
            return set()
        if condition.get("condition_type") == "Active Condition":
            return {condition["codes"][0]["code"]}
        return set().union(*(active(c) for c in condition.get("conditions", [])))

    paths = 0
    for name, state in states.items():
        moves = state.get("conditional_transition", []) + state.get("distributed_transition", [])
        for target in [state.get("direct_transition")] + [t.get("transition") for t in moves]:
            if target and target.startswith("Onset_"):
                first = state["conditional_transition"][0]
                assert first["transition"] == "Wait", name
                assert states[target]["codes"][0]["code"] in active(first["condition"]), name
                paths += 1
    assert paths > 300
