"""Measures for native care exports. Keep reference values separate from observations."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pandas as pd

from .quality import valid_hba1c

OPD = {"ambulatory", "wellness", "outpatient"}
LAB = {"4548-4": "HbA1c", "39156-5": "BMI", "8480-6": "SBP", "8462-4": "DBP"}
BENCHMARKS = {"visits": 5.0, "attendance": 77.7}
BENCHMARKS_2025 = {"visits": 5.1, "attendance": 77.7}
# National headcounts, Annual Health Report 2025 Table 4-6 (config/care_pathways.json "staffing").
# They include ward nurses, whom the care network does not simulate, so the roster of a run is
# compared with the posts of the network and these ratios are shown next to it for reference.
NATIONAL_STAFF_2025 = {"national_gp_per_specialist": 4643 / 3267,
                       "national_nurses_per_doctor": 17416 / 7910}


def staff_benchmarks() -> dict:
    """Staffing ratios of the full MOH care network (Annual Health Report 2025 posts)."""
    from ..build.network import build_network, roster
    r = roster(build_network())
    return {"gp_per_specialist": r["gp"] / r["specialists"],
            "nurses_per_doctor": r["nurses"] / (r["gp"] + r["specialists"])}


def rows(folder: Path, name: str):
    path = folder / (name + ".csv")
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as f:
            yield from csv.DictReader(f)


def read_metadata(folder, name):
    path = folder.parent / (name + ".json")
    return json.loads(path.read_text()) if path.exists() else {}


def care_stats(folder, living, reference):
    folder = Path(folder)
    required = ("care_teams", "referrals", "specialist_visits", "missed_visits", "encounters")
    if not all((folder / (key + ".csv")).is_file() for key in required):
        return None
    end = pd.Timestamp(reference).normalize()
    start = str(((end + pd.Timedelta(days=1)) - pd.DateOffset(years=1)).date())
    last = str(end.date())
    people = set(living)

    def eligible(table, date):
        for r in rows(folder, table):
            if r["PATIENT"] in people and r[date][:10] <= last:
                yield r

    teams = {r["Id"]: r for r in eligible("care_teams", "START")}
    staff = {r["Id"]: r["NAME"] for r in rows(folder, "providers")}
    orders = {}
    for r in eligible("referrals", "ORDERED"):
        if not r["TEAM"]:      # referral for a single problem: no care team, not a pathway
            continue
        team = teams.get(r["TEAM"])
        if not team or team["PATIENT"] != r["PATIENT"]:
            raise ValueError("Care team and referral disagree")
        orders[r["Id"]] = dict(patient=r["PATIENT"], team=r["TEAM"], path=team["PATHWAY"],
                               kind=r.get("ORDER_KIND", "unknown"), role=r["ROLE"], service=r["SERVICE"], code=r["REASONCODE"],
                               ordered=r["ORDERED"][:10], provider=r["PROVIDER"],
                               name=staff.get(r["PROVIDER"], ""), referrer=staff.get(r["REFERRER"], ""),
                               closed=bool(team["STOP"] and team["STOP"][:10] <= last),
                               visits=[], missed=[])
    for r in eligible("missed_visits", "DATE"):
        order = orders[r["REFERRAL"]]
        if order["patient"] != r["PATIENT"]:
            raise ValueError("Missed appointment and referral disagree")
        order["missed"].append(r["DATE"][:10])
    index = {}
    claims = (folder / "claims.csv").exists()
    for r in eligible("specialist_visits", "START"):
        order = orders[r["REFERRAL"]]
        eid = r["ENCOUNTER"]
        if (eid in index or order["patient"] != r["PATIENT"] or order["team"] != r["TEAM"]
                ):  # the clinician may differ from the order: posts change hands
            raise ValueError("Duplicate or inconsistent specialist encounter")
        order.update(name=r["NAME"], facility=r["FACILITY"])
        event = dict(date=r["START"][:10], id=eid, cost=None, claims=0 if claims else None, labs=[])
        order["visits"].append(event)
        index[eid] = event
    opd = 0
    for r in eligible("encounters", "START"):
        if r["START"][:10] >= start and r["ENCOUNTERCLASS"].lower() in OPD:
            opd += 1
        if r["Id"] in index and r["TOTAL_CLAIM_COST"]:
            index[r["Id"]]["cost"] = float(r["TOTAL_CLAIM_COST"])
    for r in rows(folder, "claims"):
        if r["APPOINTMENTID"] in index:
            index[r["APPOINTMENTID"]]["claims"] += 1
    for r in rows(folder, "observations"):
        if r["ENCOUNTER"] in index and r["CODE"] in LAB and r["DATE"][:10] <= last:
            value = f"{LAB[r['CODE']]} {r['VALUE']} {r['UNITS']}".strip()
            if r["CODE"] == "4548-4" and not valid_hba1c(r["VALUE"], r["UNITS"]):
                value = "HbA1c flagged for review"
            index[r["ENCOUNTER"]]["labs"].append(value)
    diagnosed = {r["PATIENT"] for r in eligible("conditions", "START") if r["CODE"] == "44054006"}
    reached = {o["patient"] for o in orders.values() if o["code"] == "44054006"
               and o["role"] == "Registered dietitian" and o["visits"]}
    hidden = None
    if (folder / "ground_truth_conditions.csv").exists():
        hidden = len({r["PATIENT"] for r in rows(folder, "ground_truth_conditions")
                      if r["PATIENT"] in people and r["CONDITION"] == "type2_diabetes"
                      and r["UNDIAGNOSED"].lower() == "true"})
    return dict(orders=list(orders.values()), diagnosed=len(diagnosed),
                dietitian=len(diagnosed & reached), hidden=hidden, start=start, opd=opd,
                n=len(people), roster=read_metadata(folder, "care_roster"),
                engine=read_metadata(folder, "engine"),
                targets={**(BENCHMARKS_2025 if end.year >= 2025 else BENCHMARKS),
                         **staff_benchmarks(), **NATIONAL_STAFF_2025})
