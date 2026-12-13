import csv
import json
import os
import zipfile

import pytest

from omansynth.build.catalog import GMF, VENDOR, blob_id, resolve
from omansynth.build.population import population_profile
from omansynth.analysis.localization import summarize


def test_source_lock():
    modules = json.loads((GMF / "catalog.json").read_text())["modules"]
    assert len(modules) == 257
    assert sum("synthea" in v for v in modules.values()) == 242
    assert sum("tietai" in v for v in modules.values()) == 256
    variants = {p for p, v in modules.items() if len(set(v.values())) > 1}
    assert len(variants) == 71
    for key in ("synthea", "tietai"):
        with zipfile.ZipFile(GMF / (key + ".zip")) as z:
            if key == "tietai":
                assert variants <= set(z.namelist())
            for path in z.namelist():
                assert blob_id(z.read(path)) == modules[path][key]
    for path, v in modules.items():
        if "synthea" not in v:
            assert blob_id((VENDOR / "tietai" / path).read_bytes()) == v["tietai"]


@pytest.mark.skipif(not os.getenv("SYNTHEA_JAR"), reason="requires Synthea")
def test_resolution():
    first, base, _ = resolve("synthea")
    second, alt, _ = resolve("tietai")
    assert first.keys() == second.keys()
    assert sum(base[p]["blob"] != alt[p]["blob"] for p in first) == 71


def test_profile():
    profile = population_profile("omani")
    assert len(profile["citizen"]) == 11
    for p in profile["citizen"].values():
        assert len(p["age"]) == len(p["male"]) == 18
        assert sum(p["age"]) == pytest.approx(1)
        assert all(0 <= x <= 1 for x in p["male"])
    assert sum(profile["foreign_age"]) == pytest.approx(1, abs=.001)


def test_code_coverage(tmp_path):
    folder = tmp_path / "csv"
    folder.mkdir()
    (folder / "patients.csv").write_text("Id,BIRTHDATE,DEATHDATE,GENDER\n"
        "p,2000-01-01,,F\nq,2001-01-01,,F\nr,1999-01-01,2020-01-01,F\n")
    (folder / "conditions.csv").write_text("PATIENT,CODE,DESCRIPTION,START,STOP\n"
        "p,1,X,2020-01-01,2023-01-01\np,1,X,2024-01-01,\np,2,Y,2024-01-01,2024-01-02\n"
        "q,1,X,2026-01-01,\nr,1,X,2019-01-01,\n")
    manifest = {p: {"action": "keep", "condition_codes": {"1": "X", "3": "Z"}}
                for p in ("m", "m2")}
    result = summarize(tmp_path, "20251231", manifest, "omani", "synthea")
    assert result["n"] == result["observed_codes"] == 2
    assert result["pair_count"] == 1
    with (tmp_path / "localization/condition_prevalence.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert [r["ACTIVE"] for r in rows] == ["1", "0", "0"]
    assert [r["RECORDED"] for r in rows] == ["1", "1", "0"]


def test_validation_scope_and_birthday(tmp_path):
    from omansynth.analysis.validate import write_report
    from omansynth.analysis.prevalence import Cohort
    (tmp_path / "patients.csv").write_text("Id,BIRTHDATE,DEATHDATE,GENDER,RACE,ETHNICITY\n"
        "p,2007-01-01,,F,asian,non_omani\nq,2007-01-02,,F,asian,non_omani\n")
    assert list(Cohort(tmp_path, "20250101").patients["AGE"]) == [18, 17]
    assert write_report(tmp_path, "20250101", tmp_path / "validation")["n_comparisons"] == 0


def test_total_diabetes_counts_either_type_once(tmp_path):
    from omansynth.analysis.prevalence import Cohort
    from omansynth.analysis.validate import load_targets

    (tmp_path / "patients.csv").write_text(
        "Id,BIRTHDATE,DEATHDATE,GENDER,RACE,ETHNICITY\n"
        + "".join(f"{pid},1990-01-01,,F,arab,omani\n" for pid in "abcd"))
    truth = tmp_path / "ground_truth_attributes.csv"
    truth.write_text("PATIENT,DIABETES,OMAN_TYPE1_DIABETES\n"
                     "a,,true\nb,true,\nc,true,true\nd,false,\n")
    measure = load_targets()["indicators"]["diabetes_total"]["measure"]
    assert Cohort(tmp_path, "20251231").prevalence(measure) == (75, 4)

    # A partial export cannot establish the prevalence of both types.
    truth.write_text("PATIENT,DIABETES\na,\nb,true\nc,true\nd,false\n")
    assert Cohort(tmp_path, "20251231").prevalence(measure)[1] == 0


def test_pool_uses_denominators(tmp_path):
    from omansynth.analysis.validate import pool_reports
    parts = []
    for folder, n, pct in (("a", 10, 100), ("b", 90, 0)):
        parts.append({"folder": folder})
        directory = tmp_path / folder / "validation"
        directory.mkdir(parents=True)
        (directory / "validation_prevalence.csv").write_text(
            "indicator,sex,age_group,target,weight,source,calibrate,n,simulated\n"
            f"x,T,adults,10,2,source,,{n},{pct}\n")
    assert pool_reports(tmp_path, parts)["weighted_mean_abs_error_pp"] == 0
