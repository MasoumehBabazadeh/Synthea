"""Command-line interface.

    python -m omansynth run       --population 5000 --seed 7 [--scope omani] [--formats csv|all]
    python -m omansynth build     (only build overlay + modules into build/)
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
    p.add_argument("--config", type=Path, help="pipeline YAML (default config/pipeline.yaml)")
    p.add_argument("-p", "--population", type=int)
    p.add_argument("-s", "--seed", type=int)
    p.add_argument("--clinician-seed", type=int)
    p.add_argument("--scope", choices=["omani", "non_omani", "total"])
    p.add_argument("--reference-date", help="YYYYMMDD simulation end date")
    p.add_argument("--output-dir")
    p.add_argument("--formats", nargs="+", help="csv | fhir | ccda | text | json | all")
    p.add_argument("--csv-files", nargs="+", help="subset of CSV tables (default: all)")
    p.add_argument("--include-deceased", action="store_true", default=None)
    p.add_argument("--years-of-history", type=int)
    p.add_argument("--java-heap")
    p.add_argument("--no-ground-truth", action="store_true")
    p.add_argument("--no-validate", action="store_true")
    p.add_argument("--no-dashboard", action="store_true")
    p.add_argument("--factors-file")


def _cfg(a) -> RunConfig:
    over = dict(population=a.population, seed=a.seed, clinician_seed=a.clinician_seed,
                scope=a.scope, reference_date=a.reference_date, output_dir=a.output_dir,
                formats=a.formats, csv_files=a.csv_files, include_deceased=a.include_deceased,
                years_of_history=a.years_of_history, java_heap=a.java_heap,
                factors_file=a.factors_file)
    cfg = RunConfig.from_yaml(a.config, **over)
    if a.clinician_seed is None and a.seed is not None:
        cfg.clinician_seed = a.seed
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
    r = sub.add_parser("run", help="build + simulate + post-process + validate")
    _common(r)
    b = sub.add_parser("build", help="build overlay and modules only")
    _common(b)
    v = sub.add_parser("validate", help="validate an existing CSV output folder")
    v.add_argument("--csv", type=Path, required=True)
    v.add_argument("--reference-date", default="20251231")
    v.add_argument("--out", type=Path)
    d = sub.add_parser("dashboard", help="epidemiological check dashboard computed from CSVs")
    d.add_argument("--csv", type=Path, required=True, help="folder containing patients.csv etc.")
    d.add_argument("--out", type=Path, help="HTML path (default <csv>/../dashboard/...)")
    d.add_argument("--reference-date", help="YYYYMMDD; default = latest encounter in the data")
    c = sub.add_parser("calibrate", help="iteratively fit calibration factors")
    _common(c)
    c.add_argument("--iterations", type=int, default=3)
    c.add_argument("--seeds", type=int, nargs="+", default=[101])
    c.add_argument("--damping", type=float, default=0.8)
    sub.add_parser("prepare-data", help="re-derive data/derived from data/raw")
    a = ap.parse_args(argv)

    if a.cmd == "run":
        print(json.dumps(run(_cfg(a)), indent=2))
    elif a.cmd == "build":
        cfg = _cfg(a)
        ov, mods = build(cfg, BUILD / "manual")
        print(f"overlay: {ov}\nmodules: {mods}")
    elif a.cmd == "validate":
        from .analysis.validate import write_report
        print(json.dumps(write_report(a.csv, a.reference_date, a.out or a.csv.parent / "validation"),
                         indent=2))
    elif a.cmd == "dashboard":
        from .analysis.dashboard import write_dashboard
        print(write_dashboard(a.csv, a.out, a.reference_date))
    elif a.cmd == "calibrate":
        from .analysis.calibrate import calibrate
        calibrate(_cfg(a), iterations=a.iterations, seeds=a.seeds, damping=a.damping)
    elif a.cmd == "prepare-data":
        from .data_prep.population import write_population_csv
        print(write_population_csv())
    return 0


if __name__ == "__main__":
    sys.exit(main())
