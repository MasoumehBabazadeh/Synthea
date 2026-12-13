"""The dashboard must compute everything from the CSVs (sanity checks on the sample)."""
from pathlib import Path

import pandas as pd
import pytest

from omansynth.analysis.dashboard import compute, wilson, write_dashboard

SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "sample_200_patients" / "csv"
needs_sample = pytest.mark.skipif(not (SAMPLE / "patients.csv").exists(),
                                  reason="sample output not present")


def test_wilson_bounds():
    lo, hi = wilson(10, 100)
    assert 5 < lo < 10 < hi < 18
    assert wilson(0, 50)[0] == 0


def test_reference_day_includes_late_events_and_excludes_future_data(tmp_path):
    from omansynth.analysis.prevalence import Cohort

    csv_dir = tmp_path / "csv"
    csv_dir.mkdir()
    (tmp_path / "run_summary.json").write_text('{"reference_date": "20250101"}')
    (csv_dir / "patients.csv").write_text(
        "Id,BIRTHDATE,DEATHDATE,GENDER,RACE,ETHNICITY,MARITAL,INCOME,COUNTY,CITY\n"
        "a,1990-01-01,,M,arab,omani,S,15000,Muscat,Muscat\n"
        "b,2021-01-01,,F,arab,omani,,0,Muscat,Muscat\n")
    (csv_dir / "ground_truth_attributes.csv").write_text("PATIENT,HYPERTENSION\na,true\nb,\n")
    (csv_dir / "conditions.csv").write_text(
        "PATIENT,START,STOP,CODE,DESCRIPTION\n"
        "a,2024-12-31T23:59:59Z,2025-01-01,59621000,Hypertension\n"
        "b,2025-01-01,,195967001,Asthma\n")
    (csv_dir / "observations.csv").write_text(
        "PATIENT,DATE,CODE,VALUE\na,2024-12-31T23:59:59Z,39156-5,31\na,2025-01-01,39156-5,24\n"
        "a,2024-11-01,4548-4,7.0\na,2024-12-31,4548-4,0.6\n")
    (csv_dir / "encounters.csv").write_text(
        "PATIENT,START,ENCOUNTERCLASS\na,2023-12-31T23:59:59Z,wellness\na,2024-01-01,wellness\n"
        "a,2024-12-31T23:59:59Z,wellness\na,2025-01-01,wellness\n")
    (csv_dir / "immunizations.csv").write_text(
        "PATIENT,DATE,CODE\nb,2024-12-31T23:59:59Z,19\nb,2025-01-01,03\n")
    (csv_dir / "allergies.csv").write_text(
        "PATIENT,START,CATEGORY,DESCRIPTION\na,2025-01-01,food,Peanut\n")

    cohort = Cohort(csv_dir, "20241231")
    assert cohort.truth.empty
    assert not Cohort(csv_dir, "20250101").truth.empty
    assert cohort.bmi["a"] == 31
    assert cohort.conditions["CODE"].tolist() == ["59621000"]
    assert cohort.prevalence({"type": "active", "codes": ["59621000"]}) == (50, 2)

    stats = compute(csv_dir, "20241231")
    assert stats["truth"] == []
    assert stats["measured"]["flagged_hba1c"] == 1
    hba1c = next(r for r in stats["measured"]["rows"] if r["key"] == "hba1c_diabetic")
    assert hba1c["n_measured"] == 0 and hba1c["prevalence"] is None
    assert stats["utilisation"]["by_class"][0]["n"] == 2
    assert stats["allergies"]["any_pct"] == 0
    vaccine = {r["vaccine"]: r["n"] for r in stats["children"]["coverage"]}
    assert vaccine["BCG"] == 1 and vaccine["MMR (1 dose)"] == 0
    assert next(r for r in stats["diseases"] if r["key"] == "hypertension")["active_prevalence"] == 100
    assert next(r for r in stats["measured"]["rows"] if r["key"] == "obese")["prevalence"] == 100


@needs_sample
def test_stats_match_raw_counts():
    s = compute(SAMPLE)
    p = pd.read_csv(SAMPLE / "patients.csv")
    k = s["demographics"]["kpis"]
    assert k["living"] <= len(p)
    assert sum(r["M"] + r["F"] for r in s["demographics"]["pyramid"]) == k["living"]
    # hypertension prevalence recomputed independently from conditions.csv
    c = pd.read_csv(SAMPLE / "conditions.csv", dtype={"CODE": str})
    ref = pd.Timestamp(s["meta"]["reference_date"])
    p["AGE"] = ((ref - pd.to_datetime(p["BIRTHDATE"])).dt.days / 365.25).astype(int)
    adults = p[(p["AGE"] >= 18) & p["DEATHDATE"].isna()]
    cases = set(c.loc[c["CODE"] == "59621000", "PATIENT"])
    expect = round(100 * adults["Id"].isin(cases).sum() / len(adults), 2)
    htn = next(r for r in s["diseases"] if r["key"] == "hypertension")
    assert htn["n_denominator"] == len(adults)
    assert htn["prevalence"] == expect


@needs_sample
def test_writes_html(tmp_path):
    out = write_dashboard(SAMPLE, tmp_path / "d.html")
    html = out.read_text()
    assert "/*__DATA__*/null" not in html and '"diseases"' in html
    assert (tmp_path / "d.json").exists()
    assert (tmp_path / "disease_prevalence_adults.csv").exists()


def test_dashboard_uses_run_date_before_encounter_fallback(tmp_path):
    from omansynth.analysis.dashboard import Data
    folder = tmp_path / "csv"
    folder.mkdir()
    (folder / "patients.csv").write_text("Id,BIRTHDATE,DEATHDATE\np,2007-12-31,\n")
    (folder / "encounters.csv").write_text("START\n2025-12-01\n")
    assert Data(folder, None).adults.empty
    (tmp_path / "run_summary.json").write_text('{"reference_date":"20251231"}')
    assert list(Data(folder, None).adults.index) == ["p"]
    assert Data(folder, "20251201").adults.empty
