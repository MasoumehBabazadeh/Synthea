"""Central definition of repository paths (no hard-coded paths elsewhere)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config"
EPI = CONFIG / "epidemiology"
CALIBRATION = CONFIG / "calibration"
DATA_RAW = ROOT / "data" / "raw"
DATA_DERIVED = ROOT / "data" / "derived"
DATA_REF = ROOT / "data" / "reference"
CUSTOM_MODULES = ROOT / "modules" / "oman"
JAVA_EXT = ROOT / "java"
BUILD = ROOT / "build"            # generated, git-ignored
ENGINE_DIR = ROOT / "engine"      # downloaded Synthea jar, git-ignored
