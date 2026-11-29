"""Cancer onset curves from the Oman National Cancer Registry and the
corresponding module generation / upstream-module re-parameterisation."""
from __future__ import annotations

import copy
import csv
import math
from collections import defaultdict
from typing import Any

from ..paths import ROOT
from .patching import op_scale, op_set, op_thin, validate_module
from .templates import chronic_module

Json = dict[str, Any]
GROUPS = ["0-4", "5-9", "10-14", "15-19", "20-24", "25-29", "30-34", "35-39", "40-44",
          "45-49", "50-54", "55-59", "60-64", "65-69", "70-74", "75+"]
EDGES = [5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 90]


def _read(path: str) -> list[dict]:
    with open(ROOT / path, newline="") as f:
        return list(csv.DictReader(f))


def incidence_rates(cfg: Json) -> dict[tuple[str, str], list[float]]:
    """(site, sex) -> annual incidence per person for each 5-year group."""
    reg = cfg["registry"]
    pop = {r["age_group"]: {"M": float(r["male"]), "F": float(r["female"])}
           for r in _read(reg["population"])}
    cases: dict[tuple[str, str, str], float] = defaultdict(float)
    for path in reg["cases"]:
        for r in _read(path):
            cases[(r["site"], r["sex"], r["age_group"])] += float(r["cases"])
    sites = {s for s, _, _ in cases}
    out = {}
    for site in sites:
        for sex in ("M", "F"):
            out[(site, sex)] = [cases[(site, sex, g)] / (reg["years_pooled"] * pop[g][sex])
                                for g in GROUPS]
    return out


def cumulative_curve(rates: dict, sites: list[str], sex: str) -> tuple[list[float], list[float]]:
    agg = [sum(rates.get((s, sex), [0.0] * len(GROUPS))[i] for s in sites)
           for i in range(len(GROUPS))]
    ages, cum, h, lo = [0.0], [0.0], 0.0, 0
    for edge, r in zip(EDGES, agg):
        h += r * (edge - lo)
        lo = edge
        ages.append(float(edge))
        cum.append(1 - math.exp(-h))
    return ages, cum


def generated_cancer_modules(cfg: Json, factors: Json) -> dict[str, Json]:
    rates = incidence_rates(cfg)
    mods = {}
    for key, spec in cfg["generated"].items():
        ages, male = cumulative_curve(rates, spec["sites"], "M")
        _, female = cumulative_curve(rates, spec["sites"], "F")
        full = {
            "name": f"Oman {spec['condition']['display'].split(' (')[0]}",
            "condition": spec["condition"],
            "sources": ["A: Oman National Cancer Registry 2020-2021 (MOH), Omani nationals, "
                        f"sites {spec['sites']}", "C: 5-year survival from CONCORD-3/GCC registries"],
            "onset": {"ages": ages, "male": male, "female": female},
            "diagnosis": {"at_onset": 1.0},
            "workup": spec.get("workup", []) + cfg["common_workup"],
            "careplan": cfg["common_careplan"],
            "followup": {"months": [3, 6]},
            "mortality": {"probability": round(1 - spec["survival_5y"], 4), "years": [0.3, 5]},
        }
        mods[key] = chronic_module(key, full, factor=factors.get(key, 1.0))
    return mods


def registry_onset(cfg: Json, sites: list[str]) -> Json:
    rates = incidence_rates(cfg)
    ages, male = cumulative_curve(rates, sites, "M")
    _, female = cumulative_curve(rates, sites, "F")
    return {"ages": ages, "male": male, "female": female}


def lifetime_risk(cfg: Json, sites: list[str], sex: str, age: float = 85) -> float:
    rates = incidence_rates(cfg)
    ages, cum = cumulative_curve(rates, sites, sex)
    for a, c in zip(ages, cum):
        if a >= age:
            return c
    return cum[-1]


def patch_breast(module: Json, cfg: Json, factor: float = 1.0) -> Json:
    """Re-parameterise upstream breast_cancer.json with registry lifetime risk and
    age-at-onset distribution (Omani women are diagnosed ~10 years younger)."""
    m = copy.deepcopy(module)
    rates = incidence_rates(cfg)
    ages, cum = cumulative_curve(rates, ["Breast"], "F")
    life = min(0.5, lifetime_risk(cfg, ["Breast"], "F", 90) * factor)
    st = m["states"]
    for br in st["Female"]["complex_transition"]:
        for d in br["distributions"]:
            if d["transition"] == "Pre_breastCancer":
                d["distribution"] = round(life, 6)
            elif d["transition"] == "Terminal":
                d["distribution"] = round(1 - life, 6)

    def mass(lo, hi):
        c = lambda a: next((cv for av, cv in zip(ages, cum) if av >= a), cum[-1])
        return max(0.0, c(hi) - c(lo))
    bands = {"Age 0-39": (0, 40), "Age 39-59": (40, 60), "Age 60-69": (60, 70),
             "Age 69-85": (70, 90)}
    raw = {k: mass(*v) for k, v in bands.items()}
    tot = sum(raw.values())
    dist = st["Pre_breastCancer"]["distributed_transition"]
    for d in dist:
        d["distribution"] = round(raw.get(d["transition"], 0.0) / tot, 6) if tot else 0.0
    validate_module(m)
    return m


def stock_scale_factor(cfg: Json, sites: list[str], us_lifetime: float, sex: str = "both") -> float:
    """Ratio of Oman registry lifetime risk to the upstream (US) lifetime risk."""
    if sex == "both":
        oman = (lifetime_risk(cfg, sites, "M") + lifetime_risk(cfg, sites, "F")) / 2
    else:
        oman = lifetime_risk(cfg, sites, sex)
    return oman / us_lifetime
