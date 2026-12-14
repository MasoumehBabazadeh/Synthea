"""Assemble the complete Oman module set for a Synthea run.

Output: a directory passed to Synthea with ``-d`` (local modules override the
upstream module of the same relative path and add new ones) plus a manifest
describing what was done to every module and why.
"""
from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path
from typing import Any

import yaml

from ..paths import CALIBRATION, CUSTOM_MODULES, EPI
from . import cancer, genetics, morbidity, stock_patches
from .catalog import resolve, describe
from .patching import apply_ops, bound_durations, disabled_module, validate_module
from .templates import _detection_block, _onset_block, chronic_module

Json = dict[str, Any]


def _yaml(name: str) -> Json:
    with open(EPI / name) as f:
        return yaml.safe_load(f)


def load_factors(path: Path | None = None) -> dict[str, float]:
    path = path or CALIBRATION / "factors.yaml"
    if not path.exists():
        return {}
    data = yaml.safe_load(open(path)) or {}
    return {k: float(v) for k, v in (data.get("factors") or {}).items()}


def replace_onset(module: Json, key: str, spec: Json, factor: float) -> Json:
    """Swap a vendored module's generic onset block for an Oman onset model."""
    st = module["states"]
    for n in [n for n in st if n.startswith("Onset_Age_")]:
        del st[n]
    truth = f"oman_true_{key}"
    block = _onset_block(f"Oman_{key}", spec["onset"], factor, f"Oman_{key}_Truth", st)
    st["Initial"] = dict({"type": "Initial", "remarks": [
        "Oman onset model (config/epidemiology/vendor_modules.yaml)"]}, **block)
    st.setdefault("Terminal", {"type": "Terminal"})
    entry = _detection_block(f"Oman_{key}", spec.get("diagnosis", {"at_onset": 1.0}),
                             "Onset_Entry", st)
    st[f"Oman_{key}_Truth"] = {"type": "SetAttribute", "attribute": truth, "value": True,
                               "direct_transition": entry}
    module.setdefault("remarks", []).extend(f"Oman source: {s}" for s in spec.get("sources", []))
    validate_module(module)
    return module


def build_modules(out_dir: Path, factors: dict[str, float] | None = None,
                  profile: str = "synthea", existing: Path | None = None) -> Json:
    factors = factors if factors is not None else load_factors()
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    stock, catalog, extras = resolve(profile)
    modules: dict[str, Json] = {}
    manifest: dict[str, Json] = {}

    def put(rel: str, mod: Json, action: str, why: str, source: str = "") -> None:
        validate_module(mod)
        modules[rel] = mod
        manifest[rel] = {"action": action, "why": why, "source": source}

    def _stock(rel):
        return stock[rel]

    for rel in extras:
        reason = ("Duplicate inherited disease model superseded by Oman genetics"
                  if rel == "oman_hereditary_conditions.json" else "Unpinned JAR module outside the catalog")
        put(rel, disabled_module(rel, reason), "disable", reason)
        catalog[rel] = {"base": "local-extra"}
    tuning = _yaml("module_tuning.yaml")
    # 1) disabled upstream modules
    for rel, why in tuning["disable"].items():
        put(rel, disabled_module(rel, why), "disable", why)
    # 2) declaratively tuned upstream modules
    for rel, spec in tuning["tune"].items():
        ops = []
        for op in spec["ops"]:
            op = dict(op)
            if op.get("calibrate") and op["calibrate"] in factors:
                op["factor"] = op["factor"] * factors[op["calibrate"]]
            ops.append(op)
        put(rel, apply_ops(_stock(rel), ops), "tune", spec["why"], spec.get("source", ""))
    # 3) structural cardiometabolic patches
    cm = _yaml("cardiometabolic.yaml")
    put("hypertension.json",
        stock_patches.patch_hypertension(_stock("hypertension.json"), cm["hypertension"],
                                         factors.get("hypertension", 1.0)),
        "oman", "Onset fitted to STEPS 2025 + undiagnosed phase", "A: STEPS 2025")
    put("metabolic_syndrome_disease.json",
        stock_patches.patch_diabetes(_stock("metabolic_syndrome_disease.json"),
                                     cm["type2_diabetes"], factors.get("type2_diabetes", 1.0)),
        "oman", "Diabetes/prediabetes onset fitted to STEPS 2025", "A: STEPS 2025")
    put("metabolic_syndrome_care.json",
        stock_patches.patch_diabetes_care(_stock("metabolic_syndrome_care.json"),
                                          cm["type2_diabetes"]),
        "oman", "Undiagnosed-diabetes detection gate", "A: STEPS 2025 awareness")
    cvd = {n: _stock(f"{n}.json") for n in ("myocardial_infarction",
                                             "stable_ischemic_heart_disease", "stroke",
                                             "atrial_fibrillation")}
    cvd_factor = factors.get("cardiovascular", 1.0)
    mult = {k: min(1.0, v * factors.get(k, 1.0) * cvd_factor)
            for k, v in cm["cardiovascular"]["risk_multipliers"].items()}
    stock_patches.patch_cvd(cvd, mult)
    for n, mod in cvd.items():
        put(f"{n}.json", mod, "oman", f"US risk-equation events x{mult[n]:.3f}",
            "A: STEPS 2025 CVD history; C: GBD 2021 Oman")
    put("oman_lifestyle.json", stock_patches.lifestyle_module(cm["tobacco"]), "new",
        "Oman tobacco / alcohol-dependence rates", "A: STEPS 2025")
    put("oman_body_weight.json", stock_patches.body_weight_module(_yaml("anthropometry.yaml")),
        "new", "Person-specific adult weight gain (BMI spread)", "A: STEPS 2025 BMI")
    # 4) cancers
    cc = _yaml("cancers.yaml")
    put("breast_cancer.json", cancer.patch_breast(_stock("breast_cancer.json"), cc,
                                                  factors.get("breast_cancer", 1.0)),
        "oman", "Lifetime risk & onset age from Oman Cancer Registry", "A: Oman NCR 2020-21")
    for key, mod in cancer.generated_cancer_modules(cc, factors).items():
        put(f"{key}.json", mod, "new", "Registry-derived cancer incidence", "A: Oman NCR 2020-21")
    # 5) generated chronic conditions
    for key, spec in _yaml("chronic_conditions.yaml").items():
        put(f"{key}.json", chronic_module(key, spec, factors.get(key, 1.0)), "new",
            spec["name"], "; ".join(spec.get("sources", [])))
    # 6) genetics
    for key, mod in genetics.build_genetics_modules(_yaml("genetics.yaml")).items():
        put(f"{key}.json", mod, "new", "Consanguinity-adjusted inherited blood disorders",
            "A: STEPS 2025 consanguinity; B: Oman genetic blood disorder surveys")
    # 7) vendored TIET-AI modules with Oman onset
    for key, spec in _yaml("vendor_modules.yaml").items():
        mod = stock[f"{key}.json"]
        if spec.get("keep_upstream_onset"):
            put(f"{key}.json", mod, "vendor", "TIET-AI module, upstream onset kept")
            continue
        if spec.get("registry_site"):
            spec = dict(spec, onset=cancer.registry_onset(cc, [spec["registry_site"]]))
        put(f"{key}.json", replace_onset(mod, key, spec, factors.get(key, 1.0)), "vendor+oman",
            "TIET-AI module with Oman onset/undiagnosed model",
            "; ".join(spec.get("sources", [])))
    # 8) hand-written Oman modules (if any) in modules/oman/
    for path in sorted(CUSTOM_MODULES.glob("*.json")):
        put(path.name, json.load(open(path)), "custom", "hand-written Oman module")
    # 9) common outpatient presentations the disease modules do not produce
    #    (``existing``: the rates the other modules already produce, measured by the fit)
    why = {morbidity.MODULE: "Common outpatient presentations by condition, age and sex",
           morbidity.REFERRAL_MODULE: "Specialist visits of patients referred from general practice",
           morbidity.COURSE_MODULE: "Closes outpatient problems that last longer than a few days"}
    rates = morbidity.existing_rates(existing) if existing else None
    for rel, module in morbidity.morbidity_modules(factors, rates).items():
        put(rel, module, "new", why[rel],
            "A: MOH Annual Health Report 2025 Tables 9-3, 9-4 (rates), 7-2, 1-3 (per-Omani basis), "
            "Figures 7-12, 7-13 (referrals, waiting time); "
            "D: diagnoses within a row (config/epidemiology/outpatient_morbidity.yaml)")

    # A common final layer for new ministry data across both GMF catalogs.
    for rel, item in _yaml("local_overrides.yaml").items():
        if rel not in stock and rel not in modules:
            raise ValueError(f"Unknown module {rel}")
        if manifest.get(rel, {}).get("action") == "disable":
            raise ValueError(f"Resolve disabled module policy before overriding {rel}")
        if not item.get("source") or not item.get("why") or not item.get("ops"):
            raise ValueError(f"Missing evidence or operations for {rel}")
        if item.get("expected_base") and item["expected_base"] != catalog.get(rel, {}).get("blob"):
            raise ValueError(f"Unverified base for {rel}")
        old = manifest.get(rel, {})
        ops = [dict(op) for op in item["ops"]]
        for op in ops:
            if "calibrate" in op:
                op["factor"] *= factors.get(op["calibrate"], 1.0)
        put(rel, apply_ops(modules.get(rel, stock.get(rel)), ops), "local", item["why"],
            item["source"])
        manifest[rel]["previous"] = old
    for rel, mod in stock.items():
        if rel not in manifest:
            manifest[rel] = {"action": "keep", "why": "No Oman-specific parameter override",
                             "source": catalog[rel]["base"]}
            if catalog[rel]["override"]:
                modules[rel] = mod
    # A duration cannot be negative: bound the normal ones, in every module of the build.
    for rel, mod in {**stock, **modules}.items():
        if manifest[rel]["action"] == "disable":
            continue
        fixed = copy.deepcopy(mod)
        bounded = bound_durations(fixed)
        if not bounded:
            continue
        if manifest[rel]["action"] == "keep":
            put(rel, fixed, "tune", "Lower limit for normally distributed durations: upstream could draw a "
                "procedure that ends before it starts", "D: a quarter of the mean (docs/METHODS.md)")
        else:
            modules[rel] = fixed
        manifest[rel]["bounded_durations"] = bounded
    describe({**stock, **modules}, manifest, catalog)
    for rel, mod in modules.items():
        dest = out_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(mod, indent=1))
    return manifest
