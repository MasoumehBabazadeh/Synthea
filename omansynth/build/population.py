"""Construct conditional demographic tables consumed before Synthea simulates birth."""
import csv
from math import isclose

import yaml

from ..data_prep.population import MAX_AGE, TAIL_RATIO
from ..paths import EPI, DATA_DERIVED, DATA_RAW, DATA_REF


def _read(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def fitted_male_share(age, regions):
    """Rake region by sex, then reconstruct the joint age, region and sex table.

    Age and governorate are conditionally independent given sex. The age/sex
    and governorate margins use 2025 and 2021 sources respectively.
    """
    weights = [float(a["male"]) + float(a["female"]) for a in age]
    weights = [v / sum(weights) for v in weights]
    target = [float(a["male"]) / (float(a["male"]) + float(a["female"])) for a in age]
    reg = {r["governorate"]: (int(r["male"]), int(r["female"])) for r in regions}
    # Rake the regional male share to national sex totals while preserving
    # regional odds ratios, then combine the age and region distributions.
    total = sum(m + f for m, f in reg.values())
    overall = sum(w * t for w, t in zip(weights, target))
    lo, hi = 0., 10.
    for _ in range(60):
        k = (lo + hi) / 2
        if sum((m + f) * k*m / (k*m + f) for m, f in reg.values()) / total < overall:
            lo = k
        else:
            hi = k
    out = {}
    for key, (m, f) in reg.items():
        male = k*m / (k*m + f)
        am = [w*t*male/overall for w, t in zip(weights, target)]
        af = [w*(1-t)*(1-male)/(1-overall) for w, t in zip(weights, target)]
        out[key] = {"age": [x+y for x, y in zip(am, af)],
                    "male": [x/(x+y) for x, y in zip(am, af)]}
    return out


def population_profile(scope):
    cfg = yaml.safe_load((EPI / "demographics.yaml").read_text())
    age = _read(DATA_DERIVED / "population_omani_2025_by_age_sex.csv")
    foreign = _read(DATA_REF / "population_non_omani_2025_estimate.csv")
    regions = _read(DATA_RAW / "population_omani_2021_by_governorate.csv")
    survey = cfg["adult_survey"]
    for key in ("education_pct", "household_income_omr_pct"):
        values = list(survey[key].values())
        if min(values) < 0 or not isclose(sum(values), 100, abs_tol=.2):
            raise ValueError(f"Invalid survey distribution {key}")
    if [r["age_group"] for r in age] != [r["age_group"] for r in foreign] or len(age) != 18:
        raise ValueError("Population age bins disagree")
    # The published band has no single-year counts. Reuse the declining
    # tail assumption from the population projection, without a pile-up at 100.
    tail = [TAIL_RATIO ** i for i in range(MAX_AGE - 85 + 1)]
    return dict(scope=scope, max_age=MAX_AGE, age85plus=[x / sum(tail) for x in tail],
                survey=survey, income=cfg["household_income_usd_thousands"],
                foreign_age=[float(r["share_of_non_omani"]) for r in foreign],
                foreign_male=[float(r["male_share"]) for r in foreign],
                citizen=fitted_male_share(age, regions))
