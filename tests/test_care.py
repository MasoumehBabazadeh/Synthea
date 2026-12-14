"""Care configuration, failure handling, and opt-in end-to-end tests."""
import csv
import json
import os
from collections import Counter
from datetime import datetime
from pathlib import Path

import pytest

from omansynth.build.properties import write_properties
from omansynth.care import check_exports
from omansynth.paths import CONFIG
from omansynth.pipeline import RunConfig, run


def test_complete_exports(tmp_path):
    props = write_properties(tmp_path / "settings", output_dir=tmp_path, formats=["all"],
                             csv_files="all", include_deceased=False, years_of_history=0)
    values = dict(tuple(x.strip() for x in s.split("=", 1))
                  for s in props.read_text().splitlines() if "=" in s)
    assert values["exporter.csv.excluded_files"] == ""
    assert values["exporter.years_of_history"] == "0"
    for key in ("json.export", "json.include_module_history", "symptoms.csv.export",
                "text.per_encounter_export", "clinical_note.export", "practitioner.fhir.export"):
        assert values["exporter." + key] == "true"


def test_pathway_definitions():
    cfg = json.loads((CONFIG / "care_pathways.json").read_text())
    mapping = {}
    for path in cfg["pathways"]:
        for code in path["codes"]:
            assert code not in mapping
            mapping[code] = path
        for visit in path["visits"]:
            assert visit["delay_days"] > 0 and visit["repeat_days"] >= 0
    assert mapping["44054006"] == mapping["46635009"]
    assert "714628002" not in mapping
    assert {"Diabetes nurse", "Registered dietitian", "Endocrinologist"} <= {
        v["role"] for v in mapping["44054006"]["visits"]}
    assert "44054006" in mapping["127013003"]["requires_any"]


def test_missing_exports(tmp_path):
    with pytest.raises(RuntimeError, match="Missing CSV"):
        check_exports(tmp_path, RunConfig(formats=["csv"]))


def audit(out: Path):
    """Check actual Synthea tables, independently of the relationship exporter."""
    def rows(table):
        with (out / "csv" / (table + ".csv")).open(newline="", encoding="utf8") as f:
            yield from csv.DictReader(f)

    providers = list(rows("providers"))
    staff = {r["Id"]: r for r in providers}
    assert len(staff) == len(providers) == len({r["NPI"] for r in providers})
    # Every encounter is attributed to an MOH institution, a clinic and a listed clinician.
    sites = {r["Id"]: r for r in rows("organizations")}
    assert all(r["FACILITY_LEVEL"] for r in sites.values())
    clinic = {r["ENCOUNTER"]: r for r in rows("encounter_services")}
    seen = Counter()
    for e in rows("encounters"):
        assert e["ORGANIZATION"] in sites and e["Id"] in clinic
        assert staff[e["PROVIDER"]]["ORGANIZATION"] == e["ORGANIZATION"]
        assert clinic[e["Id"]]["FACILITY_LEVEL"] == sites[e["ORGANIZATION"]]["FACILITY_LEVEL"]
        if e["ENCOUNTERCLASS"] in ("inpatient", "emergency"):
            assert "hospital" in clinic[e["Id"]]["FACILITY_LEVEL"] or e["ENCOUNTERCLASS"] == "emergency"
        seen[e["PROVIDER"]] += 1
    assert {k: int(v["ENCOUNTERS"]) for k, v in staff.items() if int(v["ENCOUNTERS"])} == dict(seen)
    members = list(rows("care_team_members"))
    assert members and all(m["PROVIDER"] in staff and m["SPECIALITY"] == staff[m["PROVIDER"]]["SPECIALITY"]
                           for m in members)
    assert len({m["ROLE"] for m in members}) > 5
    teams = {r["Id"]: r for r in rows("care_teams")}
    orders = {r["Id"]: r for r in rows("referrals")}
    diagnoses = {(r["PATIENT"], r["ENCOUNTER"], r["CODE"]) for r in rows("conditions")}
    for t in teams.values():
        assert (t["PATIENT"], t["DIAGNOSIS_ENCOUNTER"], t["CODE"]) in diagnoses
    visits = list(rows("specialist_visits"))
    index = {v["ENCOUNTER"]: v for v in visits}
    assert len(index) == len(visits) > 0
    enc = {r["Id"]: r for r in rows("encounters") if r["Id"] in index}
    assert enc.keys() == index.keys()
    for eid, v in index.items():
        e = enc[eid]
        order = orders[v["REFERRAL"]]
        t = teams[v["TEAM"]]
        assert v["PATIENT"] == e["PATIENT"] == t["PATIENT"] == order["PATIENT"]
        assert v["REASONCODE"] == e["REASONCODE"] == t["CODE"]
        assert v["PROVIDER"] == e["PROVIDER"]
        if order["FIRST_VISIT"] == eid:      # later visits may meet the successor in the post
            assert order["PROVIDER"] == v["PROVIDER"]
        assert v["ORGANIZATION"] == e["ORGANIZATION"] == staff[v["PROVIDER"]]["ORGANIZATION"]
        assert v["SPECIALITY"] == staff[v["PROVIDER"]]["SPECIALITY"]
        assert t["START"] < v["START"] and (not t["STOP"] or v["START"] < t["STOP"])
        assert datetime.fromisoformat(e["START"].replace("Z", "+00:00")) == datetime.fromisoformat(v["START"])
    for table in ("claims", "claims_transactions"):
        linked = set()
        for r in rows(table):
            key = r["APPOINTMENTID"]
            if key in index:
                assert r["PATIENTID"] == index[key]["PATIENT"]
                assert r["PROVIDERID"] == index[key]["PROVIDER"]
                linked.add(key)
        assert linked == index.keys()
    for m in rows("medications"):
        key = m["ENCOUNTER"]
        if key in index:
            assert index[key]["ROLE"] == "Endocrinologist"
            assert enc[key]["START"] <= m["START"] <= enc[key]["STOP"]
    assert {r["ENCOUNTER"] for r in rows("observations") if r["CODE"] == "29299-5"
            and r["ENCOUNTER"] in index} == index.keys()
    hidden = {r["PATIENT"] for r in rows("ground_truth_conditions")
              if r["CONDITION"] == "type2_diabetes" and r["UNDIAGNOSED"] == "True"}
    assert all(v["PATIENT"] not in hidden for v in visits if v["REASONCODE"] == "44054006")
    assert any(v["REASONCODE"] == "44054006" and v["ROLE"] == "Registered dietitian"
               for v in visits)
    if (out / "fhir").exists():
        for pid in {v["PATIENT"] for v in visits}:
            bundle = json.loads((out / "fhir" / (pid + ".json")).read_text())
            resources = {e["fullUrl"]: e["resource"] for e in bundle["entry"]}
            for key, v in index.items():
                if pid == v["PATIENT"]:
                    native = resources["urn:uuid:" + key]
                    assert native["resourceType"] == "Encounter"
                    order = resources[native["basedOn"][-1]["reference"]]
                    assert order["id"] == v["REFERRAL"] and order["resourceType"] == "ServiceRequest"
                    assert resources["urn:uuid:" + v["TEAM"]]["resourceType"] == "CareTeam"


@pytest.mark.skipif(not os.getenv("SYNTHEA_JAR"), reason="set SYNTHEA_JAR for native integration")
def test_native_care(tmp_path):
    out = tmp_path / "native"
    cfg = RunConfig.from_yaml(population=30, clinician_seed=42, seed=42, formats=["all"],
                              output_dir=str(out), dashboard=False)
    result = run(cfg)
    assert result["exported_patients"] == result["localization"]["sdoh_patients"] == 30
    assert result["localization"]["pathways"] == 40
    assert result["localization"]["route_codes"] == 99
    with (out / "csv/sdoh.csv").open() as stream:
        for row in csv.DictReader(stream):
            assert row["NATIONALITY"] == "omani"
            if row["HOUSEHOLD_INCOME_BAND_OMR"]:
                assert 19 <= int(row["AGE"]) <= 60
    assert result["care"]["missed_visits"] > 0
    roster = result["care"]["roster"]
    assert roster["sites"] == 273 and min(roster.values()) > 0
    assert result["care"]["network"]["organizations"] <= 273
    assert result["care_delivery"]["share_mismatch_pp"].keys() == {
        "clinic_type", "specialist_mix", "institution"}
    assert result["engine"] == json.loads((out / "engine.json").read_text())
    audit(out)


def test_engine_guard(tmp_path, monkeypatch):
    from omansynth.build.engine import engine_identity, ensure_jar
    jar = tmp_path / "local.jar"
    jar.write_bytes(b"unverified")
    monkeypatch.setenv("SYNTHEA_JAR", str(jar))
    monkeypatch.setenv("SYNTHEA_STRICT_SHA256", "1")
    assert not engine_identity()["matches_reference"]
    with pytest.raises(RuntimeError, match="SHA-256"):
        ensure_jar()


def test_pooled_care():
    from omansynth.analysis.calibrate_care import pool
    stats = pool([dict(n=10, visits=40, completed=2, missed=1),
                  dict(n=30, visits=160, completed=6, missed=1)])
    assert stats["per_person"] == 5 and stats["attendance"] == 80


def test_care_history(tmp_path):
    from omansynth.analysis.care_dashboard import care_stats

    def table(name, data):
        (tmp_path / (name + ".csv")).write_text(data)

    assert care_stats(tmp_path, ["p"], "20241231") is None
    table("care_teams", "Id,PATIENT,PATHWAY,START,STOP\nt,p,Diabetes,2023-01-01,\n")
    table("referrals", "Id,TEAM,PATIENT,ORDERED,REFERRER,PROVIDER,ROLE,REASONCODE,SERVICE\n"
          "a,t,p,2023-01-01,g,d,Registered dietitian,44054006,Nutrition\n"
          "b,t,p,2024-12-30,g,n,Nurse,44054006,Education\n")
    table("specialist_visits", "ENCOUNTER,PATIENT,START,TEAM,REFERRAL,PROVIDER,NAME,FACILITY\n"
          "e,p,2024-12-31T22:00:00Z,t,a,d,D,Clinic\nf,p,2025-01-01,t,b,n,N,Clinic\n")
    table("conditions", "PATIENT,START,CODE\np,2023-01-01,44054006\n")
    table("missed_visits", "PATIENT,REFERRAL,DATE\np,a,2023-01-02\n")
    table("encounters", "Id,PATIENT,START,ENCOUNTERCLASS,TOTAL_CLAIM_COST\n"
          "e,p,2024-12-31,ambulatory,75\nx,p,2023-12-31,wellness,80\ny,p,2024-01-01,inpatient,200\n")
    table("claims", "APPOINTMENTID\ne\ne\n")
    data = care_stats(tmp_path, ["p"], "20241231")
    assert data["opd"] == data["diagnosed"] == data["dietitian"] == 1
    assert data["start"] == "2024-01-01"
    seen, pending = data["orders"]
    assert seen["missed"] == ["2023-01-02"]
    assert seen["visits"][0]["cost"] == 75 and seen["visits"][0]["claims"] == 2
    assert not pending["visits"] and not pending["missed"] and not pending["closed"]
