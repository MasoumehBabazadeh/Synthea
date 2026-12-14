"""Synthea engine management: obtain the pinned jar, read stock resources from
it, and launch a simulation with the Oman overlay, modules and properties."""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from functools import lru_cache
from pathlib import Path

import yaml

from ..paths import CONFIG, ENGINE_DIR, JAVA_EXT


def _engine_cfg() -> dict:
    return yaml.safe_load(open(CONFIG / "pipeline.yaml"))["engine"]


def jar_path() -> Path:
    cfg = _engine_cfg()
    env = os.environ.get("SYNTHEA_JAR")
    return Path(env) if env else ENGINE_DIR / cfg["jar_name"]


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def engine_identity() -> dict:
    actual = digest(jar_path())
    expected = _engine_cfg()["jar_sha256"]
    return {"sha256": actual, "expected_sha256": expected, "matches_reference": actual == expected,
            "extension_sha256": digest(ext_jar()) if ext_jar().exists() else None}


def ensure_jar(verify: bool = True) -> Path:
    """Download the pinned Synthea release jar if missing; verify SHA-256."""
    cfg = _engine_cfg()
    jar = jar_path()
    if not jar.exists():
        jar.parent.mkdir(parents=True, exist_ok=True)
        print(f"[engine] downloading Synthea jar -> {jar}")
        tmp = jar.with_suffix(".part")
        with urllib.request.urlopen(cfg["jar_url"]) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        if cfg.get("jar_sha256") and digest(tmp) != cfg["jar_sha256"]:
            tmp.unlink()
            raise RuntimeError("Release download failed checksum verification. "
                               "Provide the reference jar via SYNTHEA_JAR.")
        tmp.rename(jar)
    if verify and cfg.get("jar_sha256"):
        if digest(jar) != cfg["jar_sha256"]:
            if os.getenv("SYNTHEA_STRICT_SHA256") == "1":
                raise RuntimeError("Synthea jar SHA-256 differs from the pinned release")
            print("[engine] WARNING: Synthea jar SHA-256 differs from the pinned release "
                  f"({cfg['synthea_commit']}). Module patches are validated against that "
                  "release; set SYNTHEA_JAR to the pinned jar for exact reproducibility.",
                  file=sys.stderr)
    return jar


@lru_cache(maxsize=None)
def _jar_zip() -> zipfile.ZipFile:
    return zipfile.ZipFile(ensure_jar(verify=False))


def read_stock_resource(name: str) -> str:
    return _jar_zip().read(name).decode("utf-8-sig")


def list_stock_modules() -> list[str]:
    """Relative module paths (e.g. 'asthma.json', 'heart/chf_meds.json')."""
    names = [n[len("modules/"):] for n in _jar_zip().namelist()
             if n.startswith("modules/") and n.endswith(".json")]
    return sorted(names)


def ext_jar() -> Path:
    return JAVA_EXT / "oman-synthea-ext.jar"


def run_synthea(*, overlay: Path, modules_dir: Path, properties: Path, population: int,
                seed: int, clinician_seed: int, reference_date: str | None, heap: str,
                log_file: Path, care_pathways: Path | None = None,
                care_network: Path | None = None, extra_args: list[str] | None = None) -> int:
    jar = ensure_jar()
    sep = os.pathsep
    cp = sep.join(str(p) for p in (overlay, jar, ext_jar()) if Path(p).exists())
    # Keep the reference day and numeric CSV formatting stable on other hosts.
    jvm = ["java", f"-Xmx{heap}", "-Duser.timezone=UTC", "-Duser.language=en",
           "-Dfile.encoding=UTF-8", "-cp", cp]
    cmd = jvm + ["App",
           "-p", str(population), "-s", str(seed), "-cs", str(clinician_seed),
           "-c", str(properties), "-d", str(modules_dir)]
    if reference_date:
        # -r anchors ages / population structure; -e stops the simulation clock at the
        # same date (end of that day), so no record is dated after the reference date.
        import datetime as _dt
        end = _dt.datetime.strptime(reference_date, "%Y%m%d") + _dt.timedelta(days=1)
        cmd += ["-r", reference_date, "-e", end.strftime("%Y%m%d")]
    cmd += (extra_args or []) + ["Oman"]
    if care_pathways is not None or (ext_jar().is_file() and not extra_args
                                     and properties.with_name("population_profile.json").exists()):
        if extra_args:
            raise ValueError("Extra App flags require --no-care-teams")
        cmd = jvm + ["om.synthea.care.OmanGenerator$Launcher",
                     str(properties), str(modules_dir), str(population), str(seed),
                     str(clinician_seed), reference_date or "",
                     str(care_pathways) if care_pathways else "",
                     str(care_network) if care_network else ""]
    log_file.parent.mkdir(parents=True, exist_ok=True)
    print("[engine] " + " ".join(cmd[:7]) + " ... " + " ".join(cmd[8:]))
    with open(log_file, "w") as log:
        proc = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT)
    return proc.returncode
