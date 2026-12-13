import csv
import json
from math import isclose

import pytest

from omansynth.analysis.quality import audit, screen
from omansynth.build.population import population_profile
from omansynth.cli import main


@pytest.fixture
def cohort(tmp_path):
    d = tmp_path / "csv"
    d.mkdir()
    (tmp_path / "run_summary.json").write_text('{"reference_date":"20250615"}')
    (d / "patients.csv").write_text(
        "Id,BIRTHDATE,DEATHDATE,GENDER\np,1990-06-16,,F\nq,2000-01-01,2020-06-01,M\n")
    (d / "sdoh.csv").write_text(
        "PATIENT,AS_OF,AGE,SEX\np,2025-06-15,34,F\nq,2020-06-01,20,M\n")
    (d / "encounters.csv").write_text(
        "Id,START,STOP,PATIENT\nv,2020-01-01,2020-01-02,p\nw,2020-05-01,2020-05-01,q\n")
    (d / "observations.csv").write_text(
        "PATIENT,ENCOUNTER,DATE,CODE,VALUE,UNITS,TYPE\n"
        "p,v,2020-01-01,8310-5,100.8,[degF],numeric\n"
        "p,v,2020-01-01,38265-5,-2.5,{T-score},numeric\n"
        "q,w,2020-05-01,4548-4,6.7,%,numeric\n")
    (d / "patient_expenses.csv").write_text(
        "PATIENT_ID,HEALTHCARE_EXPENSES,INSURANCE_COSTS\np,0,0\n")
    return d


def test_expenses_and_hba1c_review(cohort):
    observations = cohort / "observations.csv"
    with observations.open("a") as f:
        f.write("p,v,2020-01-01,4548-4,0.6,%,numeric\np,v,2020-01-01,4548-4,-0.2,%,numeric\n")
    original = observations.read_bytes()
    data = screen(cohort)
    assert data["hba1c_readings"] == 3 and data["hba1c_patients_flagged"] == 1
    assert data["hba1c_below_one_percent"] == data["counts"]["invalid_hba1c"] == 2
    assert data["counts"]["invalid_percentage"] == 1
    assert any("zero" in msg for msg in data["warnings"])
    assert main(["audit", str(cohort.parent)]) == 1
    assert observations.read_bytes() == original


def test_ages_snapshot_and_death(cohort):
    assert audit(cohort)["errors"] == 0
    with (cohort / "patients.csv").open("a") as f:
        f.write("r,1885-06-15,,M\ns,2026-01-01,,M\n")
    with (cohort / "sdoh.csv").open("a") as f:
        f.write("r,2025-06-14,99,M\n")
    result = audit(cohort)
    assert result["max_age"] == 140
    assert {"age_outside_profile", "invalid_birthdate", "sdoh_age_mismatch",
            "sdoh_date_mismatch", "missing_sdoh"} <= result["counts"].keys()


def test_observation_rules_and_links(cohort):
    with (cohort / "observations.csv").open("a") as f:
        for code, value, unit in (("4548-4", "6", "mg/dL"), ("4548-4", "34", "%"),
                                  ("18262-6", "-12", "mg/dL"), ("2345-7", "NaN", "mg/dL"),
                                  ("8302-2", 170, "cm"), ("29463-7", 70, "kg"),
                                  ("39156-5", 45, "kg/m2"), ("8480-6", 78, "mm[Hg]"),
                                  ("8462-4", 90, "mm[Hg]"), ("2708-6", 104, "%")):
            f.write(f"p,v,2020-01-01,{code},{value},{unit},numeric\n")
        f.write("q,v,2020-07-01,4548-4,6.1,%,numeric\n")
    (cohort / "medications.csv").write_text(
        "PATIENT,ENCOUNTER,START,STOP,BASE_COST\np,bad,1990-01-01,1989-01-01,-1\n")
    result = audit(cohort)
    assert {"unexpected_unit", "invalid_hba1c", "invalid_number", "nonpositive_measurement",
            "inconsistent_bmi", "inverted_bp", "invalid_percentage", "encounter_patient_mismatch",
            "after_death_or_snapshot", "outside_visit_day", "invalid_stop", "unknown_encounter",
            "before_birth", "invalid_cost"} <= result["counts"].keys()
    with (cohort.parent / "validation/quality_issues.csv").open() as f:
        issues = list(csv.DictReader(f))
    assert issues[0]["TABLE"] == "medications" and issues[0]["ROW"] == "2"
    assert len(issues) == result["errors"] + result["review"]


def test_age_tail():
    profile = population_profile("total")
    weights = profile["age85plus"]
    assert isclose(sum(weights), 1) and 84 + len(weights) == profile["max_age"] == 100
    assert all(a > b > 0 for a, b in zip(weights, weights[1:]))


def test_batch(cohort, tmp_path):
    part = tmp_path / "part_00001"
    part.mkdir()
    cohort.rename(part / "csv")
    batch = dict(status="complete", reference_date="20250615", living=1, requested_living=1,
                 partitions=[dict(folder=part.name, exported=2)])
    (tmp_path / "batches.json").write_text(json.dumps(batch))
    assert main(["audit", str(tmp_path)]) == 0
    assert (tmp_path / "validation/part_00001/quality_issues.csv").exists()
    batch["status"] = "incomplete"
    (tmp_path / "batches.json").write_text(json.dumps(batch))
    with pytest.raises(ValueError, match="Incomplete batch"):
        audit(tmp_path)


def test_future_scores_are_preserved_separately(cohort):
    from omansynth.postprocess import separate_future_scores
    with (cohort / "observations.csv").open("a") as f:
        f.write("p,,2025-06-16,QOLS,0.8,{score},numeric\n"
                "q,,2020-07-03,DALY,2.7,a,numeric\n"
                "p,,2024-06-16,QALY,15.3,a,numeric\n"
                "p,v,2025-06-16,4548-4,5.1,%,numeric\n")
    assert separate_future_scores(cohort, "20250615") == 2
    held = cohort.parent / "validation/excluded_annual_scores.csv"
    assert [r["CODE"] for r in csv.DictReader(held.read_text().splitlines())] == ["QOLS", "DALY"]
    assert "QALY" in (cohort / "observations.csv").read_text()
    assert audit(cohort)["counts"]["after_death_or_snapshot"] == 1


def test_death_certificate_only(cohort):
    with (cohort / "encounters.csv").open("w") as f:
        f.write("Id,START,STOP,PATIENT,CODE\nv,2020-01-01,2020-01-02,p,foo\n"
                "w,2020-05-01,2020-05-01,q,foo\nc,2020-06-03,2020-06-03,q,308646001\n")
    with (cohort / "observations.csv").open("a") as f:
        f.write("q,c,2020-06-03,69453-9,cause,,text\n"
                "q,c,2020-06-03,4548-4,6,%,numeric\n")
    assert audit(cohort)["counts"]["after_death_or_snapshot"] == 1
