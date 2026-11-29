"""Compare simulated prevalence with Omani targets and write a report."""
from __future__ import annotations

import math
from pathlib import Path

import pandas as pd
import yaml

from ..paths import CONFIG, DATA_DERIVED, DATA_RAW
from .prevalence import Cohort, population_pyramid

POPULATIONS = {  # name -> (min_age, max_age, sex)
    "all_ages": (0, 200, None), "all_ages_M": (0, 200, "M"), "all_ages_F": (0, 200, "F"),
    "adults": (18, 200, None), "F_15_49": (15, 49, "F"), "children_6_14": (6, 14, None),
    "under_20": (0, 19, None), "F_30plus": (30, 200, "F"),
}


def load_targets() -> dict:
    return yaml.safe_load(open(CONFIG / "targets.yaml"))


def steps_table() -> pd.DataFrame:
    return pd.read_csv(DATA_RAW / "steps2025_omani_indicators.csv")


def compare(cohort: Cohort, targets: dict | None = None) -> pd.DataFrame:
    targets = targets or load_targets()
    bands = targets["age_bands"]
    steps = steps_table()
    rows = []
    for name, spec in targets["indicators"].items():
        m = spec["measure"]
        w = spec.get("weight", 1)
        if "steps" in spec:
            t = steps[steps["indicator"] == spec["steps"]]
            for _, r in t.iterrows():
                if r["sex"] not in ("M", "F") or pd.isna(r["value_pct"]):
                    continue
                lo, hi = (18, 200) if r["age_group"] == "18+" else bands[r["age_group"]]
                sim, n = cohort.prevalence(m, lo, hi, r["sex"])
                rows.append(dict(indicator=name, sex=r["sex"], age_group=r["age_group"],
                                 target=float(r["value_pct"]), simulated=sim, n=n, weight=w,
                                 source=f"A: Oman STEPS 2025 p.{r['databook_page']}",
                                 calibrate=spec.get("calibrate")))
        for popname, val in (spec.get("values") or {}).items():
            lo, hi, sex = POPULATIONS[popname]
            sim, n = cohort.prevalence(m, lo, hi, sex)
            rows.append(dict(indicator=name, sex=sex or "T", age_group=popname, target=val,
                             simulated=sim, n=n, weight=w, source=spec.get("source", ""),
                             calibrate=spec.get("calibrate")))
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["abs_error_pp"] = (df["simulated"] - df["target"]).abs()
    df["rel_error"] = df["abs_error_pp"] / df["target"].where(df["target"] > 0)
    return df


def pyramid_comparison(cohort: Cohort) -> pd.DataFrame:
    sim = population_pyramid(cohort)
    tgt = pd.read_csv(DATA_DERIVED / "population_omani_2025_by_age_sex.csv").set_index("age_group")
    tot = tgt[["male", "female"]].values.sum()
    out = pd.DataFrame({"target_M_pct": tgt["male"] / tot * 100,
                        "target_F_pct": tgt["female"] / tot * 100})
    out["sim_M_pct"] = sim.get("M").reindex(out.index).values if "M" in sim else math.nan
    out["sim_F_pct"] = sim.get("F").reindex(out.index).values if "F" in sim else math.nan
    return out.round(2)


def score(df: pd.DataFrame) -> dict:
    d = df.dropna(subset=["simulated"])
    rel = d.dropna(subset=["rel_error"])
    return {"weighted_mean_abs_error_pp": round((d["abs_error_pp"] * d["weight"]).sum()
                                                / d["weight"].sum(), 3),
            "median_rel_error": round(float(rel["rel_error"].median()), 3),
            "n_comparisons": int(len(d))}


def write_report(csv_dir: Path, reference_date: str, out_dir: Path, scope: str = "omani") -> dict:
    cohort = Cohort(csv_dir, reference_date)
    df = compare(cohort)
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_dir / "validation_prevalence.csv", index=False)
    pyr = pyramid_comparison(cohort) if scope == "omani" else pd.DataFrame()
    if not pyr.empty:
        pyr.to_csv(out_dir / "validation_population_pyramid.csv")
    s = score(df)
    lines = ["# Validation report", "",
             f"* Living patients: {len(cohort.patients)}  (reference date {reference_date})",
             f"* Weighted mean absolute error: **{s['weighted_mean_abs_error_pp']} pp**; "
             f"median relative error {s['median_rel_error']:.1%} over {s['n_comparisons']} cells",
             "", "## Prevalence (%) - simulated vs target", "",
             "| indicator | sex | age | target | simulated | n | source |",
             "|---|---|---|---:|---:|---:|---|"]
    for _, r in df.iterrows():
        sim = "" if pd.isna(r["simulated"]) else f"{r['simulated']:.1f}"
        lines.append(f"| {r['indicator']} | {r['sex']} | {r['age_group']} | {r['target']:.2f} | "
                     f"{sim} | {r['n']} | {r['source']} |")
    if not pyr.empty:
        lines += ["", "## Population pyramid (% of total)", "",
                  "| age | target M | sim M | target F | sim F |", "|---|---:|---:|---:|---:|"]
        for g, r in pyr.iterrows():
            lines.append(f"| {g} | {r['target_M_pct']} | {r['sim_M_pct']} | {r['target_F_pct']} |"
                         f" {r['sim_F_pct']} |")
    (out_dir / "validation_report.md").write_text("\n".join(lines) + "\n")
    return s
