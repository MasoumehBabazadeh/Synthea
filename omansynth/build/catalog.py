"""Select one verified Generic Module Framework definition per relative path."""
from __future__ import annotations

import hashlib
import json
import zipfile
from contextlib import ExitStack

from ..paths import ROOT
from .engine import _jar_zip, list_stock_modules
from .patching import validate_module

VENDOR = ROOT / "modules" / "vendor"
GMF = VENDOR / "gmf"


def blob_id(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def resolve(profile):
    if profile not in ("synthea", "tietai"):
        raise ValueError(f"Unknown GMF source {profile}")
    lock = json.loads((GMF / "catalog.json").read_text())
    sources, catalog = {}, {}
    stock = set(list_stock_modules())
    with ExitStack() as stack:
        archives = {key: stack.enter_context(zipfile.ZipFile(GMF / (key + ".zip")))
                    for key in ("synthea", "tietai")}
        for rel, versions in lock["modules"].items():
            source = profile if profile in versions else next(iter(versions))
            expected = versions[source]
            raw = _jar_zip().read("modules/" + rel) if rel in stock else b""
            override = blob_id(raw) != expected
            if override:
                if "synthea" not in versions:
                    raw = (VENDOR / "tietai" / rel).read_bytes()
                elif rel in archives[source].namelist():
                    raw = archives[source].read(rel)
                elif versions.get("synthea") == expected and rel in archives["synthea"].namelist():
                    raw = archives["synthea"].read(rel)
                if blob_id(raw) != expected:
                    raise ValueError(f"{rel} differs from {source} at {lock[source]}. "
                                     "Use the reference Synthea JAR or rebuild the source archives.")
            sources[rel] = json.loads(raw.decode("utf-8-sig"))
            catalog[rel] = dict(base=source, revision=lock[source], blob=expected,
                                available=sorted(versions), variant=len(set(versions.values())) > 1,
                                override=override)
    return sources, catalog, sorted(stock - set(sources))


def describe(modules, manifest, catalog):
    for rel, mod in modules.items():
        validate_module(mod)
        states = mod["states"].values()
        calls = sorted({s["submodule"] + ".json" for s in states if s["type"] == "CallSubmodule"})
        missing = set(calls) - modules.keys()
        if missing:
            raise ValueError(f"Unresolved submodules in {rel}: {sorted(missing)}")
        codes = {str(c["code"]): c.get("display", "") for s in states
                 if s["type"] == "ConditionOnset" for c in s.get("codes", [])[:1]
                 if "code" in c and c.get("system", "").upper().startswith("SNOMED")}
        manifest[rel].update(catalog.get(rel, {"base": "oman"}), dependencies=calls,
                             kind="submodule" if "/" in rel else "module",
                             condition_codes=codes, state_count=len(mod["states"]),
                             effective_sha256=hashlib.sha256(json.dumps(
                                 mod, sort_keys=True, separators=(",", ":")).encode()).hexdigest())
