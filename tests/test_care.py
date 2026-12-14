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
    hospitals = cfg["clinic_visits_2025"]
    assert sum(hospitals["Cardiology"].values()) == 74100
    assert hospitals["Oncology"] == {"Royal Hospital": 16275, "As Sultan Qaboos Hospital": 1570}
    assert sum(hospitals["Nephrology"].values()) == 34373 + 1424 + 1086
    mapping = {}
    for path in cfg["pathways"]:
        assert path["lead_specialty"] in {v["specialty"] for v in path["visits"]
                                         if v["site"] == "HOSPITAL"}
        # Every visit names the clinic of the care network that holds it.
        assert all(v.get("clinic") for v in path["visits"] + [path.get("adult_visit") or path["visits"][0]])
        for code in path["codes"]:
            assert code not in mapping
            mapping[code] = path
        for visit in path["visits"]:
            assert visit["delay_days"] > 0 and visit["repeat_days"] >= 0
    assert mapping["41040004"]["adult_visit"]["specialty"] == "INTERNAL MEDICINE"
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
    scenario = json.loads((out / "care_pathways.json").read_text())
    network = json.loads((out / "care_network.json").read_text())
    leads = {code: path["lead_specialty"] for path in scenario["pathways"] for code in path["codes"]}
    leads.update({code: specialty for specialty, codes in scenario["encounter_specialties"].items()
                  for code in codes})
    assert len(staff) == len(providers) == len({r["NPI"] for r in providers})
    # Every encounter is attributed to an MOH institution, a clinic and a listed clinician.
    sites = {r["Id"]: r for r in rows("organizations")}
    assert all(r["FACILITY_LEVEL"] for r in sites.values())
    offered = {(f["name"], network["services"][s]["specialty"])
               for f in network["facilities"] for s in f["services"]}
    clinic = {r["ENCOUNTER"]: r for r in rows("encounter_services")}
    enc = {r["Id"]: r for r in rows("encounters")}
    seen = Counter()
    for e in enc.values():
        assert e["ORGANIZATION"] in sites and e["Id"] in clinic
        assert staff[e["PROVIDER"]]["ORGANIZATION"] == e["ORGANIZATION"]
        assert clinic[e["Id"]]["FACILITY_LEVEL"] == sites[e["ORGANIZATION"]]["FACILITY_LEVEL"]
        if e["ENCOUNTERCLASS"] in ("inpatient", "emergency"):
            assert "hospital" in clinic[e["Id"]]["FACILITY_LEVEL"] or e["ENCOUNTERCLASS"] == "emergency"
        # A specialist works where the network has a clinic of that specialty.
        specialty = staff[e["PROVIDER"]]["SPECIALITY"]
        if specialty in scenario["specialty_clinics"]:
            assert (sites[e["ORGANIZATION"]]["NAME"], specialty) in offered
        seen[e["PROVIDER"]] += 1
    assert {k: int(v["ENCOUNTERS"]) for k, v in staff.items() if int(v["ENCOUNTERS"])} == dict(seen)
    assert all(int(p["ENCOUNTERS"]) == seen[p["Id"]] for p in providers)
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
    assert index.keys() <= enc.keys()
    for order in orders.values():
        if order["TEAM"]:      # a referral of the outpatient module has no care team
            origin = teams[order["TEAM"]]["DIAGNOSIS_ENCOUNTER"]
            assert order["REFERRER"] == enc[origin]["PROVIDER"]
        assert (order["ORDER_KIND"] == "follow_up") == (order["REFERRER"] == order["PROVIDER"])
    linked = set()
    for row in rows("care_team_encounters"):
        event = enc[row["ENCOUNTER"]]
        assert row["PROVIDER"] == event["PROVIDER"]
        assert row["PATIENT"] == event["PATIENT"] == teams[row["TEAM"]]["PATIENT"]
        assert row["CODE"] == teams[row["TEAM"]]["CODE"]
        if row["LINK"] == "referral":
            linked.add(row["ENCOUNTER"])
    assert linked == index.keys()
    births = {r["Id"]: datetime.fromisoformat(r["BIRTHDATE"]) for r in rows("patients")}
    transition = {code: (path["lead_specialty"], path["adult_visit"]["specialty"])
                  for path in scenario["pathways"] if path.get("adult_visit") for code in path["codes"]}

    def adult(event):
        dob = births[event["PATIENT"]]
        when = datetime.fromisoformat(event["START"][:10])
        return when.year - dob.year - ((when.month, when.day) < (dob.month, dob.day)) >= 18

    # The network sends a visit for a mapped reason to general practice or to the clinic that
    # owns the problem. Those the lead specialty handled carry the clinical record of the visit.
    direct = set()
    for eid, event in enc.items():
        code = event["REASONCODE"]
        if (eid not in index and code in leads
                and event["ENCOUNTERCLASS"] in {"ambulatory", "outpatient", "virtual"}):
            lead = transition[code][1] if code in transition and adult(event) else leads[code]
            if staff[event["PROVIDER"]]["SPECIALITY"] == lead:
                assert clinic[eid]["CARE_LEVEL"] in ("specialist", "primary")
                direct.add(eid)
    assert direct
    for name in ("conditions", "medications", "observations", "procedures"):
        mapped_events = [row for row in rows(name) if row["ENCOUNTER"] in direct]
        assert mapped_events, name
        for row in mapped_events:
            assert row["PATIENT"] == enc[row["ENCOUNTER"]]["PATIENT"]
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
        # The assessment by the lead specialty moves to adult services at eighteen.
        if v["REASONCODE"] in transition and v["SPECIALITY"] in transition[v["REASONCODE"]]:
            assert v["SPECIALITY"] == transition[v["REASONCODE"]][adult(e)]
    for table in ("claims", "claims_transactions"):
        linked = set()
        for r in rows(table):
            key = r["APPOINTMENTID"]
            if key in enc:      # the clinic and clinician of the claim are those of the visit
                assert r["PATIENTID"] == enc[key]["PATIENT"]
                assert r["PROVIDERID"] == enc[key]["PROVIDER"]
                linked.add(key)
        assert linked >= direct | index.keys()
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
    assert result["quality"]["errors"] == 0
    assert result["quality"]["hba1c_readings"] > 0
    assert result["quality"]["hba1c_patients_flagged"] == 0
    assert "Max Age: 100" in (out / "synthea_run.log").read_text()
    # Verify the native export too. Cleaning only the CSV would miss this.
    hba1c = []
    for path in (out / "fhir").glob("*.json"):
        for entry in json.loads(path.read_text()).get("entry", []):
            resource = entry["resource"]
            if resource["resourceType"] == "Observation" and any(
                    code.get("code") == "4548-4" for code in resource["code"]["coding"]):
                hba1c.append(resource["valueQuantity"])
    assert hba1c and all(v["unit"] == "%" and 3 <= v["value"] <= 20 for v in hba1c)
    assert result["localization"]["pathways"] == 40
    scenario = json.loads((CONFIG / "care_pathways.json").read_text())
    assert result["localization"]["route_codes"] == sum(len(p["codes"]) for p in scenario["pathways"]) == 99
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
    from scripts.specialty_coverage import summarize
    with (out / "review.csv").open("w", newline="") as stream:
        summary = list(summarize(out, csv.writer(stream)))
    assert sum(r[9] for r in summary) == result["care"]["specialist_visits"]
    with (out / "review.csv").open(newline="") as stream:
        records = list(csv.reader(stream))
    assert {"conditions", "observations", "medications"} <= {r[8] for r in records}
    assert all(r[3] == r[10] for r in records if r[8] == "conditions")
    assert all(r[-1] == "encounter_only" for r in records if r[8] == "observations")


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


@pytest.mark.skipif(not os.getenv("SYNTHEA_JAR"), reason="set SYNTHEA_JAR for native integration")
def test_single_non_citizen_handles_no_allergies(tmp_path):
    out = tmp_path / "one patient"
    summary = run(RunConfig.from_yaml(population=1, seed=3, clinician_seed=3, scope="non_omani",
                                     formats=["csv"], csv_files=["all"], ground_truth=False,
                                     output_dir=str(out)))
    assert summary["validation"]["n_comparisons"] == 0
    assert (out / "csv/allergies.csv").read_text().startswith("START,STOP,PATIENT,ENCOUNTER,")
    assert not (out / "csv/ground_truth_conditions.csv").exists()
    data = json.loads(Path(summary["dashboard"]).with_suffix(".json").read_text())
    assert data["care"]["targets"]["visits"] is None
    assert data["demographics"]["kpis"]["living"] == 1


def test_reject_invalid_run_before_replacing_files():
    for bad in (dict(population=0), dict(years_of_history=-1), dict(reference_date="20250229"),
                dict(formats=["fhr"]), dict(csv_files=["patient"])):
        with pytest.raises(ValueError):
            RunConfig(**bad)
    assert RunConfig(csv_files=["all"]).csv_files == "all"


def test_encounter_adult_transition():
    import pandas as pd
    from scripts.specialty_coverage import at_least_18
    dates = pd.Series(["2025-05-12T23:59:59Z", "2025-05-13T00:00:00Z", "2026-01-01"])
    assert at_least_18(dates, pd.Series(["2007-05-13"] * 3)).tolist() == [False, True, True]
