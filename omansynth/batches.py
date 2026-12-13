"""Partition a large, new population into independently readable cohorts."""
from dataclasses import replace
from pathlib import Path
import csv
import json
import sqlite3
import tempfile

from .paths import ROOT
from .pipeline import run


def run_batches(cfg, batch_size):
    if batch_size <= 0 or cfg.population <= 0:
        raise ValueError("Population and batch size must be positive")
    if not {"csv", "all"}.intersection(cfg.formats) or cfg.csv_files != "all":
        raise ValueError("Batch generation requires full CSV tables (use --formats csv)")
    root = ROOT / cfg.output_dir
    root.mkdir(exist_ok=True, parents=True)
    if any(root.iterdir()):
        raise ValueError("Provide a new empty batch output directory")
    report = dict(requested_living=cfg.population, living=0, status="running", quality={"errors": 0, "review": 0},
                  module_source=cfg.module_source, scope=cfg.scope, reference_date=cfg.reference_date,
                  clinician_seed=cfg.clinician_seed, partitions=[])

    def save():
        temp = root / "batches.tmp"
        temp.write_text(json.dumps(report, indent=2))
        temp.replace(root / "batches.json")

    save()
    try:
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            db = sqlite3.connect(str(Path(tmp) / "keys.sqlite"))
            try:
                db.execute("create table patients(id text primary key)")
                for i, start in enumerate(range(0, cfg.population, batch_size)):
                    name = f"part_{i+1:05d}"
                    size = min(batch_size, cfg.population - start)
                    part = replace(cfg, population=size, seed=cfg.seed + i, output_dir=str(root / name))
                    result = run(part)
                    if i == 0:
                        report["engine"] = result["engine"]
                    if result["engine"] != report["engine"]:
                        raise ValueError("Engine changed during generation")
                    with (root / name / "csv" / "patients.csv").open(newline="") as f:
                        db.executemany("insert into patients values (?)",
                                       ((r["Id"],) for r in csv.DictReader(f)))
                    db.commit()
                    report["partitions"].append(dict(folder=name, seed=part.seed, living=size,
                                                     exported=result["exported_patients"]))
                    for key in report["quality"]:
                        report["quality"][key] += result["quality"][key]
                    report["living"] += size
                    save()
            finally:
                db.close()
        if cfg.validate and cfg.reference_date:
            from .analysis.validate import pool_reports
            report["validation"] = pool_reports(root, report["partitions"])
    except (Exception, SystemExit, KeyboardInterrupt):
        report["status"] = "incomplete"
        save()
        raise
    report["status"] = "complete"
    save()
    return report
