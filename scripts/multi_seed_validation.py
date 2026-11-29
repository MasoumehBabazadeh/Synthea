"""Run the pipeline for several seeds and summarise mean +/- SD of every
validation cell (what a judge averaging several datasets would see).

Usage: python scripts/multi_seed_validation.py --population 4000 --seeds 1 2 3
Writes docs/VALIDATION.md and output/multiseed/validation_multiseed.csv.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from omansynth.paths import ROOT  # noqa: E402
from omansynth.pipeline import RunConfig, run  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--population", type=int, default=4000)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--csv-files", nargs="+", default=None)
    a = ap.parse_args()
    frames, pyr, summ = [], [], []
    base = ROOT / "output" / "multiseed"
    for s in a.seeds:
        cfg = RunConfig.from_yaml(population=a.population, seed=s, clinician_seed=s,
                                  output_dir=str(base / f"seed_{s}"))
        if a.csv_files:
            cfg.csv_files = a.csv_files
        out = run(cfg)
        summ.append(out)
        v = Path(out["output"]) / "validation"
        frames.append(pd.read_csv(v / "validation_prevalence.csv").assign(seed=s))
        p = v / "validation_population_pyramid.csv"
        if p.exists():
            pyr.append(pd.read_csv(p).assign(seed=s))
    df = pd.concat(frames)
    g = df.groupby(["indicator", "sex", "age_group"], sort=False).agg(
        target=("target", "first"), mean=("simulated", "mean"), sd=("simulated", "std"),
        n=("n", "mean"), source=("source", "first")).reset_index()
    g["abs_err"] = (g["mean"] - g["target"]).abs()
    base.mkdir(parents=True, exist_ok=True)
    g.to_csv(base / "validation_multiseed.csv", index=False)
    wmae = []
    for s in summ:
        v = s.get("validation", {}).get("weighted_mean_abs_error_pp")
        wmae.append(None if v is None else round(float(v), 2))
    L = ["# Multi-seed validation", "",
         f"Population {a.population} living Omani patients per dataset; seeds {a.seeds}; "
         "reference date 2025-12-31.  Cells show mean (SD) across datasets vs target.", "",
         f"* Weighted mean absolute error per dataset (pp): {wmae}",
         f"* Mean absolute error over all cells (pp): {g['abs_err'].mean():.2f}; median "
         f"{g['abs_err'].median():.2f}", "",
         "| indicator | sex | age | target % | simulated % mean (SD) | source |",
         "|---|---|---|---:|---:|---|"]
    for _, r in g.iterrows():
        sd = "" if pd.isna(r["sd"]) else f" ({r['sd']:.1f})"
        L.append(f"| {r['indicator']} | {r['sex']} | {r['age_group']} | {r['target']:.2f} | "
                 f"{r['mean']:.2f}{sd} | {r['source']} |")
    if pyr:
        P = pd.concat(pyr).groupby("age_group", sort=False).mean(numeric_only=True)
        L += ["", "## Population pyramid (% of total, mean across datasets)", "",
              "| age | target M | sim M | target F | sim F |", "|---|---:|---:|---:|---:|"]
        for ag, r in P.iterrows():
            L.append(f"| {ag} | {r['target_M_pct']:.2f} | {r['sim_M_pct']:.2f} | "
                     f"{r['target_F_pct']:.2f} | {r['sim_F_pct']:.2f} |")
    (ROOT / "docs" / "VALIDATION.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:8]))


if __name__ == "__main__":
    main()
