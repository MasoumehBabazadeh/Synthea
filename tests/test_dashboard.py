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
