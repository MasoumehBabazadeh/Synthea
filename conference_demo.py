"""Run a fresh, fixed-size CSV demonstration and check its exported relationships."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def preflight():
    if sys.version_info < (3, 10):
        raise SystemExit("Use Python 3.12 for the tested conference setup.")
    if not shutil.which("java"):
        raise SystemExit("Install Java 21 or add it to PATH. See CONFERENCE.md.")
    java = subprocess.run(["java", "-version"], capture_output=True, text=True)
    version = re.search(r'version "(\d+)', java.stderr + java.stdout)
    if java.returncode or not version or int(version[1]) < 17:
        raise SystemExit("Java 17 or higher required. Java 21 was tested.")
    if shutil.disk_usage(ROOT).free < 1024**3:
        raise SystemExit("Allow at least 1 GiB free disk space for this demo.")
    manifest = ROOT / "SHA256SUMS"
    if manifest.is_file():
        for line in manifest.read_text().splitlines():
            expected, name = line.split("  ", 1)
            path = ROOT / name
            if not path.is_file():
                raise SystemExit(f"Missing release file {name}. Extract the entire archive.")
            with path.open("rb") as f:
                h = hashlib.sha256()
                for block in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(block)
            if h.hexdigest() != expected:
                raise SystemExit(f"Release file changed: {name}. Extract a fresh copy for this demo.")
    print(f"Python {sys.version.split()[0]}, Java {version[1]}. Checking the simulation engine.", flush=True)


def main():
    preflight()
    os.environ["SYNTHEA_STRICT_SHA256"] = "1"
    bundled = ROOT / "engine/synthea-with-dependencies.jar"
    if bundled.exists():
        os.environ["SYNTHEA_JAR"] = str(bundled)
    try:
        from omansynth.pipeline import RunConfig, run
        from omansynth.build.engine import ensure_jar
    except ImportError as exc:
        raise SystemExit(f"{exc}. Activate the conference environment following CONFERENCE.md.") from exc
    ensure_jar()
    # Keep each demonstration independent of all other outputs.
    base = ROOT / "output"
    base.mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="conference-", dir=base))
    print(f"Generating 30 synthetic Omani nationals using seed 42. New folder {out}", flush=True)
    result = run(RunConfig.from_yaml(population=30, seed=42, clinician_seed=42, scope="omani",
                 formats=["csv"], output_dir=str(out), reference_date="20251231", care_teams=True,
                 include_deceased=False, years_of_history=0, module_source="synthea", csv_files="all"))
    with (out / "specialty_coverage.csv").open("w", newline="", encoding="utf-8") as report:
        subprocess.run([sys.executable, str(ROOT / "scripts/specialty_coverage.py"), str(out),
                        "--linked-events", str(out / "specialist_events.csv")],
                       stdout=report, check=True)
    stats = json.loads(Path(result["dashboard"]).with_suffix(".json").read_text())
    kpi = stats["demographics"]["kpis"]
    if (kpi["living"] != 30 or kpi["omani_pct"] != 100 or
            stats["meta"]["reference_date"] != "2025-12-31" or
            result["localization"]["sdoh_patients"] != 30 or
            stats["measured"]["hba1c_screen"]["flagged"] != result["quality"]["hba1c_below_one_percent"]):
        raise SystemExit(f"Dashboard and export checks failed. Inspect {out}")
    print("Technical checks passed for 30 people and the configured specialty routes.")
    print(f"Scheduled care visits across all roles: {result['care'].get('specialist_visits', 0)}")
    print("Review before interpreting clinical results")
    for note in result["quality"]["warnings"]:
        print(f"  - {note}")
    print("Dashboard", result["dashboard"])
    print("Audit", out / "specialty_coverage.csv")


if __name__ == "__main__":
    main()
