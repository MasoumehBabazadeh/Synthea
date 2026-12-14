"""Command-line interface.

    python -m omansynth run       --population 5000 --seed 7 [--scope omani] [--formats csv|all]
    python -m omansynth build     (only write overlay + modules to build/manual/ for inspection)
    python -m omansynth audit output/sample
    python -m omansynth validate  --csv output/csv
    python -m omansynth dashboard --csv output/csv [--out FILE.html] [--reference-date YYYYMMDD]
    python -m omansynth calibrate --population 3000 --iterations 3
    python -m omansynth prepare-data  (re-derive data/derived from data/raw)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .pipeline import RunConfig, build, run
from .paths import BUILD


def _common(p: argparse.ArgumentParser) -> None:
    """Run options. Every option is optional: unset ones fall back to
    config/pipeline.yaml (defaults shown in brackets)."""
    g = p.add_argument_group("population & simulation")
    g.add_argument("-p", "--population", type=int, help="number of LIVING patients [1000]")
    g.add_argument("-s", "--seed", type=int, help="random seed, reproducible [2025]")
    g.add_argument("--clinician-seed", type=int, help="seed of the clinician directory; keep it "
                   "fixed so separate runs share the same clinicians [2025]")
    g.add_argument("--scope", choices=["omani", "non_omani", "total"],
                   help="Omani nationals, expatriates or whole resident population [omani]")
    g.add_argument("--reference-date", help="YYYYMMDD: ages anchored and simulation stopped "
                   "here [20251231]")
    g.add_argument("--include-deceased", action="store_true", default=None,
                   help="also export patients who died before the reference date [off]")
    g.add_argument("--years-of-history", type=int,
                   help="keep only the last N years of records; 0 = whole life [0]")
    g = p.add_argument_group("output")
    g.add_argument("--output-dir", help="where results go; a previous run there is replaced "
                   "[output]")
    g.add_argument("--formats", nargs="+", choices=["csv", "fhir", "ccda", "text", "json", "all"])
    g.add_argument("--csv-files", nargs="+",
                   help="keep only these CSV tables, e.g. patients conditions [all]")
    g = p.add_argument_group("optional steps (all on by default; skip to save time)")
    g.add_argument("--no-care-teams", action="store_true",
                   help="keep population localization and skip the care module")
    g.add_argument("--no-ground-truth", action="store_true",
                   help="skip ground_truth_*.csv (true vs diagnosed status)")
    g.add_argument("--no-validate", action="store_true",
                   help="skip the comparison with config/targets.yaml")
    g.add_argument("--no-dashboard", action="store_true",
                   help="skip the HTML epidemiology dashboard")
    g = p.add_argument_group("advanced")
    g.add_argument("--module-source", choices=["synthea", "tietai"],
                   help="preferred source for shared GMF modules (default synthea)")
    g.add_argument("--config", type=Path, help="alternative pipeline YAML "
                   "[config/pipeline.yaml]")
    g.add_argument("--java-heap", help="Java max heap, raise for big populations [4g]")
    g.add_argument("--factors-file", help="alternative calibration factors YAML "
                   "[config/calibration/factors.yaml]")


def _cfg(a) -> RunConfig:
    over = dict(module_source=a.module_source, population=a.population, seed=a.seed, clinician_seed=a.clinician_seed,
                scope=a.scope, reference_date=a.reference_date, output_dir=a.output_dir,
                formats=a.formats, csv_files=a.csv_files, include_deceased=a.include_deceased,
                years_of_history=a.years_of_history, java_heap=a.java_heap,
                factors_file=a.factors_file)
    cfg = RunConfig.from_yaml(a.config, **over)
    if cfg.csv_files == ["all"]:
        cfg.csv_files = "all"
    if a.no_care_teams:
        cfg.care_teams = False
    if a.no_ground_truth:
        cfg.ground_truth = False
    if a.no_validate:
        cfg.validate = False
    if a.no_dashboard:
        cfg.dashboard = False
    return cfg


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="omansynth", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="build + simulate + post-process + validate + dashboard "
                       "(the only command most users need)")
    _common(r)
    r.add_argument("--batch-size", type=int, help="split into separate CSV cohorts with distinct seeds")
    b = sub.add_parser("build", help="only write the Oman overlay and all modules to "
                       "build/manual/ (to inspect them; not needed before run)")
    _common(b)
    q = sub.add_parser("audit", help="check individual CSV records and report errors and review flags")
    q.add_argument("path", type=Path, help="CSV directory, run or complete batch")
    q.add_argument("--reference-date", help="YYYYMMDD, defaults to run snapshot or 20251231")
    q.add_argument("--out", type=Path, help="report directory (default validation/)")
    v = sub.add_parser("validate", help="validate an existing CSV output folder")
    v.add_argument("--csv", type=Path, required=True)
    v.add_argument("--reference-date", help="YYYYMMDD. Defaults to run date or 20251231")
    v.add_argument("--out", type=Path)
    d = sub.add_parser("dashboard", help="epidemiological check dashboard computed from CSVs")
    d.add_argument("--csv", type=Path, required=True, help="folder containing patients.csv etc.")
    d.add_argument("--out", type=Path, help="HTML path (default <csv>/../dashboard/...)")
    d.add_argument("--reference-date", help="YYYYMMDD. Defaults to run date or latest encounter")
    c = sub.add_parser("calibrate", help="refit config/calibration/factors.yaml "
                       "(only after changing epidemiology YAMLs)")
    _common(c)
    c.add_argument("--iterations", type=int, default=3)
    c.add_argument("--seeds", type=int, nargs="+", default=[101])
    c.add_argument("--damping", type=float, default=0.8)
    u = sub.add_parser("calibrate-utilisation", help="refit births, visits and outpatient "
                       "episodes to the MOH Annual Health Report (docs/UTILISATION.md)")
    _common(u)
    u.add_argument("--iterations", type=int, default=3)
    u.add_argument("--seeds", type=int, nargs="+", default=[401, 402])
    u.add_argument("--damping", type=float, default=0.8)
    u.add_argument("--workers", type=int, default=1, help="cohorts simulated at the same time")
    u.add_argument("--first-iterations", type=int, default=3,
                   help="rounds of the first step (births, dental, birth spacing, injuries)")
    u.add_argument("--skip-first-step", action="store_true",
                   help="keep births, dental, birth-spacing and injury factors; refit visits only")
    sub.add_parser("prepare-data", help="re-derive data/derived from data/raw "
                   "(only after editing data/raw)")
    a = ap.parse_args(argv)

    if a.cmd == "run":
        from .batches import run_batches
        result = run(_cfg(a)) if a.batch_size is None else run_batches(_cfg(a), a.batch_size)
        print(json.dumps(result, indent=2))
    elif a.cmd == "build":
        cfg = _cfg(a)
        ov, mods = build(cfg, BUILD / "manual")
        print(f"overlay: {ov}\nmodules: {mods}")
    elif a.cmd == "audit":
        from .analysis.quality import audit
        result = audit(a.path, a.reference_date, a.out)
        print(json.dumps(result, indent=2))
        return int(result["errors"] > 0)
    elif a.cmd == "validate":
        from .analysis.validate import write_report
        from .analysis.prevalence import run_metadata
        meta = run_metadata(a.csv)
        ref = a.reference_date or meta.get("reference_date") or "20251231"
        print(json.dumps(write_report(a.csv, ref, a.out or a.csv.parent / "validation",
                                      meta.get("scope", "omani")),
                         indent=2))
    elif a.cmd == "dashboard":
        from .analysis.dashboard import write_dashboard
        print(write_dashboard(a.csv, a.out, a.reference_date))
    elif a.cmd == "calibrate":
        from .analysis.calibrate import calibrate
        calibrate(_cfg(a), iterations=a.iterations, seeds=a.seeds, damping=a.damping)
    elif a.cmd == "calibrate-utilisation":
        from .analysis.calibrate_utilisation import calibrate
        calibrate(_cfg(a), iterations=a.iterations, seeds=a.seeds, damping=a.damping,
                  first_step=not a.skip_first_step, workers=a.workers,
                  first_iterations=a.first_iterations)
    elif a.cmd == "prepare-data":
        from .data_prep.population import write_population_csv
        print(write_population_csv())
    return 0


if __name__ == "__main__":
    sys.exit(main())
