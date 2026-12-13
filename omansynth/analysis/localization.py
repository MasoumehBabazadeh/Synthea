"""Count distinct people with charted codes. No inference of disease from a module name."""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from datetime import date
from itertools import combinations
from pathlib import Path

from .care_dashboard import rows


def _write(path, columns, data):
    with path.open("w", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns.split())
        writer.writerows(data)


def _age(born, ref):
    dob = date.fromisoformat(born)
    return ref.year - dob.year - ((ref.month, ref.day) < (dob.month, dob.day))


def _pct(k, n):
    return round(100 * k / n, 4) if n else None


def summarize(out: Path, reference, manifest, scope, profile):
    """Build an audit from native CSVs before optional file filtering."""
    folder = out / "csv"
    audit = out / "localization"
    audit.mkdir(exist_ok=True)
    ref = date.fromisoformat(f"{reference[:4]}-{reference[4:6]}-{reference[6:]}")
    cutoff = ref.isoformat()
    people = {}
    denominators = Counter()
    for r in rows(folder, "patients"):
        if r["BIRTHDATE"] > cutoff or (r["DEATHDATE"] and r["DEATHDATE"] <= cutoff):
            continue
        age = _age(r["BIRTHDATE"], ref)
        band = next(name for limit, name in [(18,"0-17"), (30,"18-29"), (45,"30-44"),
                                             (60,"45-59"), (1000,"60+")] if age < limit)
        group = (r["GENDER"], band)
        people[r["Id"]] = group
        denominators[group] += 1
    n = len(people)
    code_modules = defaultdict(list)
    labels = {}
    for name, spec in manifest.items():
        if spec["action"] != "disable":
            for code, title in spec.get("condition_codes", {}).items():
                code_modules[code].append(name)
                labels[code] = title
    # Consolidate repeat records into one patient per code, even across modules.
    ever, active = defaultdict(set), defaultdict(set)
    for r in rows(folder, "conditions"):
        pid = r["PATIENT"]
        if pid not in people or r["START"][:10] > cutoff:
            continue
        code = r["CODE"]
        if r.get("SYSTEM") and "snomed" not in r["SYSTEM"].lower():
            code = r["SYSTEM"] + "|" + code
        labels.setdefault(code, r["DESCRIPTION"])
        ever[code].add(pid)
        if not r["STOP"] or r["STOP"][:10] > cutoff:
            active[code].add(pid)
    scenario = (json.loads((out / "care_pathways.json").read_text())
                if (out / "care_pathways.json").exists() else {})
    routes = {code: path["name"] for path in scenario.get("pathways", []) for code in path["codes"]}
    orders, visits = defaultdict(set), defaultdict(set)
    for table, index, field in (("referrals", orders, "ORDERED"), ("specialist_visits", visits, "START")):
        for r in rows(folder, table):
            if r[field][:10] <= cutoff and r["PATIENT"] in people:
                index[r["REASONCODE"]].add(r["PATIENT"])
    by_code = []
    for code, label in sorted(labels.items()):
        by_code.append(dict(code=code, label=label, recorded=len(ever[code]), active=len(active[code]),
                            pct=_pct(len(ever[code]), n), modules=sorted(code_modules[code]),
                            pathway=routes.get(code, ""), referred=len(orders[code]),
                            seen=len(visits[code])))
    def strata():
        for code in sorted(labels):
            recorded = Counter(people[p] for p in ever[code])
            current = Counter(people[p] for p in active[code])
            for group, den in sorted(denominators.items()):
                yield (code, labels[code], *group, den, recorded[group], current[group],
                       _pct(recorded[group], den), _pct(current[group], den))
    _write(audit / "condition_prevalence.csv",
           "CODE LABEL SEX AGE N RECORDED ACTIVE RECORDED_PCT ACTIVE_PCT", strata())
    # Record co-occurrence within the exported history, not causality or simultaneous onset.
    pairs = []
    observed = sorted(code for code in labels if ever[code])
    for a, b in combinations(observed, 2):
        both = len(ever[a] & ever[b])
        if both:
            pairs.append((a, b, len(ever[a]), len(ever[b]), both, n, _pct(both,n)))
    _write(audit / "cooccurrence.csv", "CODE_A CODE_B N_A N_B BOTH N BOTH_PCT", pairs)
    modules = []
    for name, spec in sorted(manifest.items()):
        ids = set()
        for code in spec.get("condition_codes", {}):
            ids.update(ever[code])
        modules.append(dict(name=name, action=spec["action"], base=spec.get("base", "oman"),
                            kind=spec.get("kind","native"), evidence=spec.get("source",""),
                            codes=len(spec.get("condition_codes", {})), matched=len(ids),
                            variant=spec.get("variant", False)))
    _write(audit / "module_coverage.csv", "MODULE KIND BASE ACTION SOURCE CODES PATIENTS_MATCHING_CODES",
           ((m["name"], m["kind"], m["base"], m["action"], m["evidence"], m["codes"], m["matched"])
            for m in modules))
    sd = defaultdict(Counter)
    indicators = ["FOOD_INSECURITY", "NO_VEHICLE_ACCESS", "SEVERE_HOUSING_COST_BURDEN",
                  "UNEMPLOYED", "UNINSURED", "EDUCATION_GROUP", "HOUSEHOLD_INCOME_BAND_OMR"]
    ids = set()
    for r in rows(folder, "sdoh"):
        if r["PATIENT"] not in people:
            continue
        if r["PATIENT"] in ids:
            raise ValueError("Duplicate SDOH patient")
        ids.add(r["PATIENT"])
        for key in indicators:
            if r[key]:
                sd[key][r[key]] += 1
    if (folder / "sdoh.csv").exists() and ids != set(people):
        raise ValueError("SDOH snapshot does not cover all living patients")
    result = dict(scope=scope, profile=profile, n=n, reference_date=cutoff,
                  actions=dict(Counter(m["action"] for m in modules)), modules=modules,
                  conditions=by_code, sdoh=dict(sd), sdoh_patients=len(ids),
                  pathways=len(scenario.get("pathways", [])), route_codes=len(routes),
                  observed_codes=len(observed), pair_count=len(pairs))
    (audit / "coverage.json").write_text(json.dumps(result, indent=1, ensure_ascii=False))
    return {k:v for k,v in result.items() if k not in ("conditions","modules","sdoh")}
