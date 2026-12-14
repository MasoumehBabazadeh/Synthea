"""Common outpatient presentations, generated from the MOH Annual Health Report 2025.

Tables 9-3 and 9-4 print outpatient morbidity per 10,000 population by condition, age and
sex.  ``report_rates`` puts them on a per-Omani basis; ``morbidity_modules`` writes

* a module that adds, for every row, age band and sex, the episodes the disease modules do
  not already produce: a first visit in general practice or accident and emergency, and for a
  share of them a referral;
* a module that takes a referred patient through the specialist visits;
* a module that closes the problems that last longer than a few days.

config/epidemiology/outpatient_morbidity.yaml explains each choice.
"""
from __future__ import annotations

import csv
import re
from functools import lru_cache
from pathlib import Path

import yaml

from ..paths import CALIBRATION, EPI
from .network import REPORT

Json = dict
BANDS = [("0-4", 0, 5), ("5-9", 5, 10), ("10-19", 10, 20), ("20-29", 20, 30), ("30-39", 30, 40),
         ("40-49", 40, 50), ("50-59", 50, 60), ("60+", 60, 200)]
SEXES = {"M": "Male", "F": "Female"}
EXISTING = CALIBRATION / "outpatient_existing.csv"
MODULE = "oman_outpatient_morbidity.json"
REFERRAL_MODULE = "oman_specialist_referral.json"
COURSE_MODULE = "oman_outpatient_course.json"
OLDEST = 85                                       # upper end of the last band for age overlaps
AGE_GROUPS = [("0-4", 0, 5), ("5-14", 5, 15), ("15-59", 15, 60), ("60+", 60, 200)]   # Table 7-2
TOTAL = "Total (rate per 10,000 population)"      # all classified episodes, Tables 9-3/9-4


def band_of(age: float) -> str:
    return next(name for name, low, high in BANDS if low <= age < high)


def _rows(rel: str) -> list[dict]:
    with open(REPORT / rel, newline="", encoding="utf8") as fh:
        return list(csv.DictReader(fh))


@lru_cache(maxsize=None)
def load_spec() -> Json:
    spec = yaml.safe_load((EPI / "outpatient_morbidity.yaml").read_text(encoding="utf8"))
    course = {}
    for row in spec["rows"]:
        row.setdefault("existing", [])
        for c in row["concepts"]:
            c.setdefault("ages", [0, 200])
            kind = "chronic" if c.get("chronic") else tuple(c["days"]) if "days" in c else "acute"
            if course.setdefault(c["code"], kind) != kind:
                raise ValueError(f"outpatient_morbidity.yaml: {c['code']} has two different courses")
    return spec


@lru_cache(maxsize=None)
def visits_per_person() -> dict:
    """{(nationality, sex, age group): outpatient visits per person in 2025} (Table 7-2)."""
    out = {}
    for r in _rows("opd-utilisation/t7-02_04_opd_visits_by_institution_type_nationality_sex_age.csv"):
        if r["table_no"] == "7-2" and r["measure"] == "mean_visits_per_person_per_year" and r["value"]:
            out[(r["nationality"], r["sex"], r["age_group"])] = float(r["value"])
    return out


@lru_cache(maxsize=None)
def nationality_factor() -> dict:
    """Report rate (all residents) -> rate among Omanis, per sex and age band.

    With N the population and r the yearly visits per person,
        rate_all x N_all = rate_omani x (N_omani + ratio x N_non_omani),
    where ratio = r_non_omani / r_omani is printed by sex and age group in Table 7-2 and taken
    as the same for every condition.
    """
    visits = visits_per_person()
    names = {"M": "Male", "F": "Female"}
    people = {}
    for r in _rows("context-other-providers/t1-3_population_age_sex.csv"):
        sex = {"males_no": "M", "females_no": "F"}.get(r["measure"])
        if sex is None or r["age_group"] == "Total":
            continue
        low = int(re.match(r"\d+", r["age_group"]).group())
        key = (sex, low, r["population"] == "Omani population")
        people[key] = people.get(key, 0.0) + float(r["value"])
    out = {}
    for sex in SEXES:
        for band, start, end in BANDS:
            everyone = weighted = 0.0
            for (s, low, omani), n in people.items():
                if s != sex or omani or not start <= low < end:
                    continue
                group = next(g for g, a, b in AGE_GROUPS if a <= low < b)
                ratio = visits[("Non-Omani", names[sex], group)] / visits[("Omani", names[sex], group)]
                own = people[(sex, low, True)]
                everyone += n
                weighted += own + ratio * (n - own)
            out[(sex, band)] = everyone / weighted
    return out


@lru_cache(maxsize=None)
def report_rates() -> dict:
    """{(row, sex, band): episodes per Omani per year} for every printed row."""
    factor = nationality_factor()
    wanted = {v: k for k, v in SEXES.items()}
    out = {}
    for r in _rows("morbidity/t9-03_05_opd_morbidity_rate_by_age_sex_2025.csv"):
        sex = wanted.get(r["sex"])
        if sex is None or r["age_group"] == "Total" or not r["value"]:
            continue
        out[(r["condition"].rstrip("#*"), sex, r["age_group"])] = \
            float(r["value"]) / 1e4 * factor[(sex, r["age_group"])]
    return out


def existing_rates(path: Path | None = None) -> dict:
    """{(row, sex, band): episodes per person per year} already produced by other modules."""
    path = path or EXISTING
    if not path.exists():
        return {}
    with open(path, newline="", encoding="utf8") as fh:
        return {(r["row"], r["sex"], r["age_band"]): float(r["rate"]) for r in csv.DictReader(fh)}


def added_rates(existing: dict | None = None, clipped: list | None = None) -> dict:
    """{(row, sex, band): episodes per Omani per year} the module has to add.  Cells where the
    disease modules already produce more than the report are appended to ``clipped``."""
    existing = existing_rates() if existing is None else existing
    report = report_rates()
    out = {}
    for row in load_spec()["rows"]:
        for sex in SEXES:
            for band, _, _ in BANDS:
                key = (row["row"], sex, band)
                if key not in report:
                    continue          # a row of the other sex
                out[key] = max(0.0, report[key] - existing.get(key, 0.0))
                if clipped is not None and existing.get(key, 0.0) > report[key]:
                    clipped.append((key, report[key], existing[key]))
        if not any(k[0] == row["row"] for k in out):
            raise ValueError(f"outpatient_morbidity.yaml: row '{row['row']}' is not in Tables 9-3/9-4")
    return out


def _slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")


def _overlap(ages: list, start: int, end: int) -> float:
    """Share of the band [start, end) in which a diagnosis limited to ``ages`` can be given."""
    end = min(end, OLDEST)
    return max(0.0, min(ages[1], end) - max(ages[0], start)) / (end - start)


def wait_weeks() -> list:
    """Referral to first specialist visit: 10th to 90th percentile of the average waits for a
    new outpatient visit per hospital and quarter of 2025 (Figure 7-13)."""
    path = REPORT / "referral-inpatient-procedures/fig7-13_opd_new_visit_wait_weeks_by_hospital_quarter.csv"
    if not path.exists():
        return list(load_spec()["settings"]["referral"]["wait_weeks"])
    values = sorted(float(r["value"]) for r in _rows(str(path.relative_to(REPORT)))
                    if "2025" in r["quarter"] and r["value"])
    pick = lambda q: values[min(len(values) - 1, int(q * len(values)))]
    return [round(pick(0.1), 1), round(pick(0.9), 1)]


def _owners() -> dict:
    """{diagnosis code: specialist clinic that sees it after referral} (routing table)."""
    from .network import load_routing
    return {code: c["service"] for code, c in load_routing()["conditions"].items()
            if c["management"] == "referral"}


def _code(code: str, display: str) -> list:
    return [{"system": "SNOMED-CT", "code": code, "display": display}]


def _visits_distribution(mean: float, most: int) -> list:
    """Specialist visits per referral: one new-patient visit plus a Poisson number of follow-ups,
    at most ``most`` visits, with the asked mean."""
    import math

    def weights(lam: float) -> list:
        w = [math.exp(-lam) * lam ** k / math.factorial(k) for k in range(most)]
        return [x / sum(w) for x in w]

    want = max(1.0, min(mean, most - 1.0))
    low, high = 0.0, 4.0 * most
    for _ in range(60):                       # the cut at ``most`` lowers the mean: solve for it
        lam = (low + high) / 2
        got = sum((k + 1) * x for k, x in enumerate(weights(lam)))
        low, high = (lam, high) if got < want else (low, lam)
    return [(k + 1, x) for k, x in enumerate(weights((low + high) / 2)) if x >= 5e-5]


def morbidity_modules(factors: dict | None = None, existing: dict | None = None,
                      report: dict | None = None) -> dict:
    """{file name: module}.  Fitted factors (config/calibration/factors.yaml):

    * ``outpatient_emergency`` scales the share of added episodes seen in accident and emergency;
    * ``outpatient_non_curative`` is the yearly number of visits without a diagnosis per
      classified episode of the report;
    * ``referral_<clinic>`` scales the referred share of first visits, ``followup_<clinic>`` is
      the mean number of specialist visits per referral;
    * ``outpatient_morbidity`` = 0 switches the three modules off.

    ``report`` receives what was left out: cells with no diagnosis possible at that age and
    cells the disease modules already over-produce.
    """
    factors = factors or {}
    report = {} if report is None else report
    spec = load_spec()
    cfg, ref = spec["settings"], spec["settings"]["referral"]
    on = factors.get("outpatient_morbidity", 1.0) > 0
    urgent = factors.get("outpatient_emergency", 1.0)
    clipped: list = []
    rates = added_rates(existing, clipped)
    owners = _owners()
    display, course = {}, {}
    lanes: dict[tuple, dict] = {}          # (sex, band) -> {(gate key): probability per draw}
    gates: dict[tuple, dict] = {}          # gate key -> definition
    clinics: set = set()
    dropped = []
    for row in spec["rows"]:
        emergency = min(0.95, row.get("emergency", 0.0) * urgent)
        for sex in SEXES:
            for band, start, end in BANDS:
                rate = rates.get((row["row"], sex, band), 0.0) if on else 0.0
                if rate <= 0:
                    continue
                able = [(c, _overlap(c["ages"], start, end)) for c in row["concepts"]]
                able = [(c, share) for c, share in able if share > 0]
                if not able:
                    dropped.append((row["row"], sex, band, round(rate, 5)))
                    continue
                total = sum(c["weight"] for c, _ in able)
                for c, share in able:
                    code = c["code"]
                    display[code] = c["display"]
                    course[code] = "chronic" if c.get("chronic") else tuple(c["days"]) if "days" in c else "acute"
                    clinic = owners.get(code)
                    referred = 0.0
                    if clinic:
                        referred = min(ref["max_share"], c.get("refer", ref["share"])
                                       * factors.get(f"referral_{clinic}", 1.0))
                        clinics.add(clinic)
                    per_draw = rate * c["weight"] / total / share / cfg["draws_per_year"]
                    for lane, part in (("Clinic", (1 - emergency) * (1 - referred)),
                                       ("Emergency", emergency), ("Referred", (1 - emergency) * referred)):
                        if part <= 0:
                            continue
                        lo, hi = c["ages"]
                        limited = lo > start or hi < min(end, OLDEST)
                        key = (code, lane, lo if limited else 0, hi if limited else 200,
                               c.get("pregnant", True))
                        gates[key] = {"code": code, "lane": lane, "ages": [key[2], key[3]],
                                      "pregnant": key[4], "clinic": clinic}
                        cell = lanes.setdefault((sex, band), {})
                        cell[key] = cell.get(key, 0.0) + per_draw * part
    report["dropped"], report["clipped"] = dropped, clipped
    gap = round(365.25 * 24 / cfg["draws_per_year"])            # hours between draws
    hours = lambda n: {"quantity": int(n), "unit": "hours"}
    states: Json = {
        "Initial": {"type": "Initial", "direct_transition": "Start"},
        "Start": {"type": "Delay", "range": {"low": 1, "high": gap, "unit": "hours"},
                  "direct_transition": "Draw"},
        "Wait": {"type": "Delay", "exact": hours(gap), "direct_transition": "Draw"},
        "End_Open": {"type": "EncounterEnd", "direct_transition": "Wait"},
        "End_Acute": {"type": "EncounterEnd", "distributed_transition": [
            {"transition": f"Recover_{d}", "distribution": round(1 / len(cfg["recover_days"]), 6)}
            for d in cfg["recover_days"]]},
    }
    states["End_Acute"]["distributed_transition"][-1]["distribution"] = round(
        1 - sum(d["distribution"] for d in states["End_Acute"]["distributed_transition"][:-1]), 6)
    for d in cfg["recover_days"]:
        # The draw after an episode comes one period after the previous one, as without an episode.
        states[f"Recover_{d}"] = {"type": "Delay", "exact": hours(24 * d), "direct_transition": f"Resolve_{d}"}
        states[f"Resolve_{d}"] = {"type": "ConditionEnd", "referenced_by_attribute": "outpatient_problem",
                                  "direct_transition": f"Rest_{d}"}
        states[f"Rest_{d}"] = {"type": "Delay", "exact": hours(gap - 24 * d), "direct_transition": "Draw"}
    routine = factors.get("outpatient_non_curative", 0.0) if on else 0.0
    if routine > 0:
        kind = cfg["non_curative"]
        for (row, sex, band), rate in report_rates().items():
            if row == TOTAL:
                lanes.setdefault((sex, band), {})[(TOTAL,)] = routine * rate / cfg["draws_per_year"]
        states["Check_Up"] = {"type": "Encounter", "encounter_class": "ambulatory",
                              "codes": _code(kind["code"], kind["display"]),
                              "direct_transition": "End_Open"}
    most = int(ref["max_visits"])
    for clinic in sorted(clinics):
        dist = _visits_distribution(factors.get(f"followup_{clinic}", ref["visits"]), most)
        entries = [{"transition": f"Visits_{n}", "distribution": round(p, 6)} for n, p in dist]
        entries[0]["distribution"] = round(1 - sum(e["distribution"] for e in entries[1:]), 6)
        states[f"Plan_{clinic}"] = {"type": "Simple", "distributed_transition": entries}
        for mode, flag in (("Close", True), ("Open", False)):
            states[f"End_Referred_{clinic}_{mode}"] = {"type": "EncounterEnd",
                                                       "direct_transition": f"Flag_{clinic}_{mode}"}
            states[f"Flag_{clinic}_{mode}"] = {"type": "SetAttribute", "attribute": "outpatient_referral_close",
                                               "value": flag, "direct_transition": f"Plan_{clinic}"}
    for n in range(1, most + 1):
        states[f"Visits_{n}"] = {"type": "SetAttribute", "attribute": "outpatient_referral_visits",
                                 "value": n, "direct_transition": "Wait"}
    busy = {"condition_type": "And", "conditions": [
        {"condition_type": "Attribute", "attribute": "outpatient_referral_visits", "operator": "is not nil"},
        {"condition_type": "Attribute", "attribute": "outpatient_referral_visits", "operator": ">=", "value": 1}]}
    names = {}
    for key, gate in sorted(gates.items(), key=lambda kv: tuple(str(x) for x in kv[0])):
        code, lane = gate["code"], gate["lane"]
        name = f"{_slug(display[code])}_{lane}"
        emergency = lane == "Emergency"
        kind = cfg["emergency_encounter"] if emergency else cfg["encounter"]
        attribute = "outpatient_referral" if lane == "Referred" else "outpatient_problem"
        keep = course[code] != "acute"
        if lane == "Referred":
            end = f"End_Referred_{gate['clinic']}_{'Open' if course[code] == 'chronic' else 'Close'}"
        else:
            end = "End_Open" if keep else "End_Acute"
        states[f"Onset_{name}"] = {
            "type": "ConditionOnset", "target_encounter": f"Visit_{name}",
            "assign_to_attribute": attribute, "codes": _code(code, display[code]),
            "direct_transition": f"Visit_{name}"}
        states[f"Visit_{name}"] = {
            "type": "Encounter", "encounter_class": "emergency" if emergency else "ambulatory",
            "reason": attribute, "codes": _code(kind["code"], kind["display"]),
            "direct_transition": end}
        checks = []
        lo, hi = gate["ages"]
        outside = []
        if lo > 0:
            outside.append({"condition_type": "Age", "operator": "<", "quantity": lo, "unit": "years"})
        if hi < 200:
            outside.append({"condition_type": "Age", "operator": ">=", "quantity": hi, "unit": "years"})
        if not gate["pregnant"]:
            outside.append({"condition_type": "Attribute", "attribute": "pregnant", "operator": "==", "value": True})
        # A problem that is still open does not start again.  The check also keeps this module
        # from taking over the record another module opened for the same code (a COVID-19 fever):
        # the engine returns the open record instead of a new one, and this module would then
        # close it on its own schedule, before its start when the other module ran first.
        outside.append({"condition_type": "Active Condition", "codes": _code(code, display[code])})
        if outside:
            checks.append({"condition": outside[0] if len(outside) == 1 else
                           {"condition_type": "Or", "conditions": outside}, "transition": "Wait"})
        if lane == "Referred":   # one referral at a time: otherwise general practice keeps the patient
            other = f"{_slug(display[code])}_Clinic"
            checks.append({"condition": busy, "transition": f"Onset_{other}"})
            if f"Onset_{other}" not in states:
                states[f"Onset_{other}"] = {
                    "type": "ConditionOnset", "target_encounter": f"Visit_{other}",
                    "assign_to_attribute": "outpatient_problem", "codes": _code(code, display[code]),
                    "direct_transition": f"Visit_{other}"}
                states[f"Visit_{other}"] = {
                    "type": "Encounter", "encounter_class": "ambulatory", "reason": "outpatient_problem",
                    "codes": _code(cfg["encounter"]["code"], cfg["encounter"]["display"]),
                    "direct_transition": "End_Open" if keep else "End_Acute"}
        if checks:
            gate_name = f"Gate_{name}" + (f"_{lo}_{hi}" if (lo, hi) != (0, 200) else "") + \
                ("" if gate["pregnant"] else "_np")
            states[gate_name] = {"type": "Simple", "conditional_transition":
                                 checks + [{"transition": f"Onset_{name}"}]}
            names[key] = gate_name
        else:
            names[key] = f"Onset_{name}"
    names[(TOTAL,)] = "Check_Up"
    branches = []
    for sex in SEXES:
        for i, (band, _, high) in enumerate(BANDS):
            cell = lanes.get((sex, band), {})
            merged: dict[str, float] = {}
            for key, p in cell.items():
                merged[names[key]] = merged.get(names[key], 0.0) + p
            dist = [{"transition": name, "distribution": round(p, 8)}
                    for name, p in sorted(merged.items()) if round(p, 8) > 0]
            total = sum(d["distribution"] for d in dist)
            if total >= 1:
                raise ValueError(f"outpatient morbidity: more than one episode per draw for {sex} {band}")
            dist.append({"transition": "Wait", "distribution": round(1 - total, 8)})
            gender = {"condition_type": "Gender", "gender": sex}
            cond = gender if i == len(BANDS) - 1 else {"condition_type": "And", "conditions": [
                gender, {"condition_type": "Age", "operator": "<", "quantity": high, "unit": "years"}]}
            branches.append({"condition": cond, "distributions": dist})
    states["Draw"] = {"type": "Simple", "complex_transition": branches}
    used = {t for st in states.values() for t in _targets(st)} | {"Initial"}
    states = {k: v for k, v in states.items() if k in used}
    main = {"name": "Oman outpatient morbidity", "gmf_version": 2,
            "remarks": ["Common outpatient presentations added to the disease modules so that episodes by",
                        "condition, age and sex follow MOH Annual Health Report 2025, Tables 9-3 and 9-4.",
                        "Generated from config/epidemiology/outpatient_morbidity.yaml."],
            "states": states}
    return {MODULE: main, REFERRAL_MODULE: _referral_module(ref),
            COURSE_MODULE: _course_module({c: v for c, v in course.items() if isinstance(v, tuple)}, display)}


def morbidity_module(factors: dict | None = None, existing: dict | None = None) -> Json:
    return morbidity_modules(factors, existing)[MODULE]


def _targets(state: Json) -> list:
    out = [state["direct_transition"]] if "direct_transition" in state else []
    for key in ("distributed_transition", "conditional_transition", "complex_transition"):
        for t in state.get(key, []):
            if "transition" in t:
                out.append(t["transition"])
            out += [d["transition"] for d in t.get("distributions", [])]
    return out


def _referral_module(ref: Json) -> Json:
    """Specialist visits of a referred patient: a new-patient visit after the waiting time, then
    follow-up visits; the problem is closed at the last one unless it is chronic."""
    weeks = lambda pair: {"low": round(pair[0] * 7), "high": round(pair[1] * 7), "unit": "days"}
    left = lambda op: {"condition_type": "Attribute", "attribute": "outpatient_referral_visits",
                       "operator": op, "value": 1}
    visit = lambda kind, then: {
        "type": "Encounter", "encounter_class": kind["class"], "reason": "outpatient_referral",
        "codes": _code(kind["code"], kind["display"]), "direct_transition": then}
    count = lambda then: {"type": "Counter", "attribute": "outpatient_referral_visits",
                          "action": "decrement", "direct_transition": then}
    states = {
        "Initial": {"type": "Initial", "direct_transition": "Referred"},
        "Referred": {"type": "Guard", "allow": {"condition_type": "And", "conditions": [
            {"condition_type": "Attribute", "attribute": "outpatient_referral_visits", "operator": "is not nil"},
            left(">=")]}, "direct_transition": "Appointment"},
        "Appointment": {"type": "Delay", "range": weeks(wait_weeks()), "direct_transition": "New_Visit"},
        "New_Visit": visit(ref["new_visit"], "End_New_Visit"),
        "End_New_Visit": {"type": "EncounterEnd", "direct_transition": "Count_New_Visit"},
        "Count_New_Visit": count("More"),
        "More": {"type": "Simple", "conditional_transition": [
            {"condition": left(">="), "transition": "Interval"}, {"transition": "Finish"}]},
        "Interval": {"type": "Delay", "range": weeks(ref["follow_up_weeks"]), "direct_transition": "Follow_Up"},
        "Follow_Up": visit(ref["follow_up"], "End_Follow_Up"),
        "End_Follow_Up": {"type": "EncounterEnd", "direct_transition": "Count_Follow_Up"},
        "Count_Follow_Up": count("More"),
        "Finish": {"type": "Simple", "conditional_transition": [
            {"condition": {"condition_type": "Attribute", "attribute": "outpatient_referral_close",
                           "operator": "==", "value": True}, "transition": "Close"},
            {"transition": "Referred"}]},
        "Close": {"type": "ConditionEnd", "referenced_by_attribute": "outpatient_referral",
                  "direct_transition": "Referred"},
    }
    return {"name": "Oman specialist referral", "gmf_version": 2,
            "remarks": ["Specialist visits after a referral made by the outpatient morbidity module.",
                        "Generated from config/epidemiology/outpatient_morbidity.yaml."],
            "states": states}


def _course_module(days: dict, display: dict) -> Json:
    """Closes the longer problems: every week an open one ends with probability 7 / mean duration."""
    states: Json = {"Initial": {"type": "Initial", "direct_transition": "Week"},
                    "Week": {"type": "Delay", "exact": {"quantity": 7, "unit": "days"},
                             "direct_transition": "Week"}}
    codes = sorted(days)
    for i, code in enumerate(codes):
        name, then = _slug(display[code]), (f"Check_{_slug(display[codes[i + 1]])}" if i + 1 < len(codes) else "Week")
        p = round(min(1.0, 7 / (sum(days[code]) / 2)), 6)
        states[f"Check_{name}"] = {"type": "Simple", "conditional_transition": [
            {"condition": {"condition_type": "Active Condition", "codes": _code(code, display[code])},
             "transition": f"Chance_{name}"}, {"transition": then}]}
        states[f"Chance_{name}"] = {"type": "Simple", "distributed_transition": [
            {"transition": f"Close_{name}", "distribution": p}, {"transition": then, "distribution": round(1 - p, 6)}]}
        states[f"Close_{name}"] = {"type": "ConditionEnd", "codes": _code(code, display[code]),
                                   "direct_transition": then}
    if codes:
        states["Week"]["direct_transition"] = f"Check_{_slug(display[codes[0]])}"
    return {"name": "Oman outpatient course", "gmf_version": 2,
            "remarks": ["Closes the outpatient problems that last longer than a few days.",
                        "Generated from config/epidemiology/outpatient_morbidity.yaml."],
            "states": states}
