"""Derive the 2025 Omani population pyramid (5-year age x sex).

Method (documented in docs/METHODS.md section 2):
  1. Start from the official 2021 Omani population by 5-year group and sex
     (NCSI denominators published in the Oman Cancer Registry 2021, Table 1).
  2. Expand to single years (uniform within group; 75+ spread over 75-94 with
     geometric decline), age the cohort by 4 years (2021 -> 2025), and apply
     age-specific annual survival derived from 2025 Omani deaths by age
     (MOH Births & Deaths Facts 2025) divided by the 2021 population.
  3. Insert the 2022-2025 Omani live-birth cohorts (MOH B&D Facts 2025),
     split by the observed 2025 sex ratio at birth (31,467 M : 30,447 F).
  4. Rake the result so the broad age shares equal the official 2025 NCSI
     mid-year shares (<5: 11.1%, 5-14: 25.6%, 15-49: 51.5%, 50-59: 5.7%,
     60+: 6.2%) and the total equals 3,039,349 Omanis.
"""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

from ..paths import DATA_RAW, DATA_DERIVED

GROUPS_5Y = ["0-4", "5-9", "10-14", "15-19", "20-24", "25-29", "30-34", "35-39",
             "40-44", "45-49", "50-54", "55-59", "60-64", "65-69", "70-74",
             "75-79", "80-84", "85+"]
ANCHORS_2025 = {  # NCSI mid-2025 via MOH Health Facts 2025
    (0, 4): 0.111, (5, 14): 0.367 - 0.111, (15, 49): 0.515, (50, 59): 0.057, (60, 110): 0.062,
}
TOTAL_2025 = 3_039_349
MAX_AGE = 100


def _read(name):
    with open(DATA_RAW / name, newline="") as f:
        return list(csv.DictReader(f))


def _expand_2021() -> dict[str, np.ndarray]:
    pop = {"M": np.zeros(MAX_AGE + 1), "F": np.zeros(MAX_AGE + 1)}
    for r in _read("population_omani_2021_by_age_sex.csv"):
        g = r["age_group"]
        for sex, col in (("M", "male"), ("F", "female")):
            n = float(r[col])
            if g == "75+":
                w = 0.88 ** np.arange(0, 26)           # 75..100 geometric decline
                pop[sex][75:101] += n * w / w.sum()
            else:
                lo, hi = (int(x) for x in g.split("-"))
                pop[sex][lo:hi + 1] += n / (hi - lo + 1)
    return pop


def _annual_mortality(pop2021) -> np.ndarray:
    """Sex-pooled single-year death probability from 2025 deaths / population."""
    deaths = {r["age_group"]: float(r["deaths_omani"]) for r in _read("deaths_omani_2025_by_age.csv")}
    q = np.zeros(MAX_AGE + 1)
    total = pop2021["M"] + pop2021["F"]
    spans = {"0": (0, 0), "1-4": (1, 4), "85+": (85, MAX_AGE)}
    for g, d in deaths.items():
        lo, hi = spans.get(g) or tuple(int(x) for x in g.split("-"))
        q[lo:hi + 1] = min(0.5, d / max(total[lo:hi + 1].sum(), 1.0))
    return q


def derive_population_2025() -> dict[str, np.ndarray]:
    pop = _expand_2021()
    q = _annual_mortality(pop)
    births = {int(r["year"]): float(r["live_births_omani"]) for r in _read("births_omani_live_by_year.csv")}
    male_share_at_birth = 31467 / (31467 + 30447)
    for year in (2022, 2023, 2024, 2025):
        for sex in ("M", "F"):
            aged = np.zeros_like(pop[sex])
            aged[1:] = pop[sex][:-1] * (1 - q[:-1])
            aged[-1] += pop[sex][-1] * (1 - q[-1])
            share = male_share_at_birth if sex == "M" else 1 - male_share_at_birth
            aged[0] = births[year] * share * (1 - q[0] / 2)
            pop[sex] = aged
    # rake to official broad-age anchors
    total = pop["M"] + pop["F"]
    for (lo, hi), share in ANCHORS_2025.items():
        hi = min(hi, MAX_AGE)
        factor = share * TOTAL_2025 / total[lo:hi + 1].sum()
        for sex in pop:
            pop[sex][lo:hi + 1] *= factor
    return pop


def to_5y(pop) -> list[dict]:
    rows = []
    for g in GROUPS_5Y:
        lo, hi = (85, MAX_AGE) if g == "85+" else tuple(int(x) for x in g.split("-"))
        rows.append({"age_group": g,
                     "male": int(round(pop["M"][lo:hi + 1].sum())),
                     "female": int(round(pop["F"][lo:hi + 1].sum()))})
    return rows


def write_population_csv(out: Path | None = None) -> Path:
    out = out or DATA_DERIVED / "population_omani_2025_by_age_sex.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = to_5y(derive_population_2025())
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["age_group", "male", "female"])
        w.writeheader()
        w.writerows(rows)
    return out


if __name__ == "__main__":
    p = write_population_csv()
    print(open(p).read())
