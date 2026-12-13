"""Run a bounded visit interval experiment. Never rewrite deployment settings.

python -m omansynth.analysis.calibrate_care
"""
from __future__ import annotations

import json
from pathlib import Path

from ..paths import BUILD
from ..pipeline import RunConfig, run
from .care_dashboard import BENCHMARKS, OPD, rows


def measure(out: Path) -> dict:
    directory = out / "csv"
    population = sum(1 for _ in rows(directory, "patients"))
    outpatient = sum(r["START"].startswith("2024-") and r["ENCOUNTERCLASS"].lower() in OPD
                     for r in rows(directory, "encounters"))
    completed = sum(1 for _ in rows(directory, "specialist_visits"))
    missed = sum(1 for _ in rows(directory, "missed_visits"))
    return dict(n=population, visits=outpatient, completed=completed, missed=missed)


def pool(samples):
    totals = {metric: sum(r[metric] for r in samples)
              for metric in ("n", "visits", "completed", "missed")}
    attempts = totals["completed"] + totals["missed"]
    return dict(**totals, per_person=totals["visits"] / totals["n"],
                attendance=100 * totals["completed"] / attempts if attempts else None)


def deviation(stats):
    return abs(stats["per_person"] - BENCHMARKS["visits"])


def experiment(root: Path):
    report = {"reference": BENCHMARKS, "runs": []}

    def simulate(stage, scale, seeds, n):
        samples = []
        for seed in seeds:
            out = root / f"{stage}_{scale}_{seed}"
            summary = run(RunConfig.from_yaml(
                population=n, seed=seed, clinician_seed=seed, care_repeat_scale=scale,
                formats=["csv"], csv_files="all", scope="omani", reference_date="20241231",
                include_deceased=False, years_of_history=0, care_teams=True,
                dashboard=False, validate=False, output_dir=str(out)))
            result = measure(out)
            samples.append(result)
            report["runs"].append(dict(stage=stage, scale=scale, seed=seed, **result))
            report["engine"] = summary["engine"]
            report["roster"] = summary["care"]["roster"]
        return pool(samples)

    grid = {scale: simulate("fit", scale, (71, 72), 400) for scale in (1.0, 0.8, 1.25)}
    best = min(grid, key=lambda x: deviation(grid[x]))
    check = simulate("check", best, (81, 82), 400)
    # Reject a schedule that misses the proxy by over 5% on separate seeds.
    # This is an engineering tolerance, not a clinical standard.
    selected = 1.0 if deviation(check) > 0.05 * BENCHMARKS["visits"] else best
    confirm = simulate("confirm", selected, (91, 92), 1000)
    report.update(fit=grid, candidate=best, check=check, selected=selected, confirmation=confirm)
    (root / "care_calibration.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    print(json.dumps(experiment(BUILD / "care_calibration"), indent=2))
