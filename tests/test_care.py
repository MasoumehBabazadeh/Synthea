"""Care configuration, failure handling, and opt-in end-to-end tests."""
import csv
import json
import os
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
        assert v["PROVIDER"] == e["PROVIDER"] == order["PROVIDER"]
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
                              output_dir=str(out), dashboard=False, validate=False)
    result = run(cfg)
    assert result["exported_patients"] == 30
    audit(out)
