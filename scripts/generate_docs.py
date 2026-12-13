"""Generate docs/PARAMETERS.md and docs/MODULES.md from the configuration.

Usage: python scripts/generate_docs.py [path/to/module_manifest.json]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from omansynth.paths import CALIBRATION, EPI, ROOT  # noqa: E402
from omansynth.build.genetics import expected_prevalence  # noqa: E402


def curve_row(spec):
    ages = spec["ages"]
    fmt = lambda xs: " / ".join(f"{a:g}:{100 * v:.2f}%" for a, v in zip(ages, xs))
    return fmt(spec["male"]), fmt(spec["female"])


def parameters_md() -> str:
    L = ["# Parameter catalogue", "",
         "Selected settings from [the configuration](../config/). Evidence labels identify "
         "**A** Oman official statistic (NCSI / MOH / STEPS 2025 / Cancer Registry), "
         "**B** Oman peer-reviewed study, **C** GCC/MENA estimate, **D** modelling assumption.",
         "", "Onset curves use `age:cumulative-%` before calibration. See [methods](METHODS.md) for interpretation.", ""]
    cm = yaml.safe_load(open(EPI / "cardiometabolic.yaml"))
    L += ["## Cardiometabolic (patched upstream modules)", ""]
    for key in ("hypertension", "type2_diabetes"):
        m, f = curve_row(cm[key]["onset"])
        L += [f"### {key}", f"* module: `{cm[key]['module']}`", f"* male onset: {m}",
              f"* female onset: {f}", f"* diagnosis model: `{cm[key]['diagnosis']}`", ""]
    L += ["### Cardiovascular risk multipliers (thinning of US risk-equation events)", "",
          "| module | multiplier |", "|---|---:|"]
    L += [f"| {k} | {v} |" for k, v in cm["cardiovascular"]["risk_multipliers"].items()]
    L += ["", f"### Tobacco / alcohol\n`{cm['tobacco']}`", ""]
    an = yaml.safe_load(open(EPI / "anthropometry.yaml"))
    L += ["## Anthropometry", "", f"* Synthea lifecycle: `{an['synthea_lifecycle']}`",
          f"* weight shocks: `{an['weight_shock_fraction']}`", ""]
    g = yaml.safe_load(open(EPI / "genetics.yaml"))
    L += ["## Genetics (consanguinity-adjusted)", "", "| population | first cousin | second/distant |"
          " none | F background |", "|---|---:|---:|---:|---:|"]
    for pop, c in g["consanguinity"].items():
        L.append(f"| {pop} | {c['first_cousin']} | {c['second_cousin_or_distant']} | {c['none']} "
                 f"| {c['F_background']} |")
    L += ["", "| population | HbS | beta-thal | alpha+ | alpha0 | G6PD def. |",
          "|---|---:|---:|---:|---:|---:|"]
    for pop, q in g["allele_frequencies"].items():
        L.append(f"| {pop} | {q['HbS']} | {q['beta_thal']} | {q['alpha_plus']} | "
                 f"{q['alpha_zero']} | {q['G6PD_def']} |")
    e = expected_prevalence(g, "omani")
    L += ["", "Expected Omani genotype prevalence (analytic): " + ", ".join(
        f"{k} {100 * v:.2f}%" for k, v in e.items()), ""]
    L += ["## Generated chronic-condition modules", "",
          "| module | condition (SNOMED) | male onset | female onset | diagnosis | sources |",
          "|---|---|---|---|---|---|"]
    for key, s in yaml.safe_load(open(EPI / "chronic_conditions.yaml")).items():
        m, f = curve_row(s["onset"])
        L.append(f"| {key} | {s['condition']['display']} ({s['condition']['code']}) | {m} | {f} "
                 f"| `{s.get('diagnosis')}` | {'<br>'.join(s.get('sources', []))} |")
    L += ["", "## Vendored TIET-AI modules - Oman onset", "",
          "| module | male onset | female onset | diagnosis | sources |", "|---|---|---|---|---|"]
    for key, s in yaml.safe_load(open(EPI / "vendor_modules.yaml")).items():
        if "onset" not in s:
            L.append(f"| {key} | {'registry: ' + s['registry_site'] if s.get('registry_site') else 'upstream onset kept'} | | | |")
            continue
        m, f = curve_row(s["onset"])
        L.append(f"| {key} | {m} | {f} | `{s.get('diagnosis')}` | {'<br>'.join(s.get('sources', []))} |")
    cc = yaml.safe_load(open(EPI / "cancers.yaml"))
    L += ["", "## Cancers (Oman National Cancer Registry 2020-2021)", "",
          "| module | registry sites | SNOMED | 5-y survival |", "|---|---|---|---:|"]
    for key, s in cc["generated"].items():
        L.append(f"| {key} | {', '.join(s['sites'])} | {s['condition']['code']} | {s['survival_5y']} |")
    L += [f"| breast_cancer (upstream) | Breast | 254837009 | upstream |",
          "", "See the [module inventory](MODULES.md) for tuning and exclusions."]
    fac = yaml.safe_load(open(CALIBRATION / "factors.yaml")) or {}
    L += ["", "## Calibration factors", "", f"_{fac.get('note', '')}_", "",
          "| key | factor |", "|---|---:|"]
    L += [f"| {k} | {v} |" for k, v in (fac.get("factors") or {}).items()]
    return "\n".join(L) + "\n"


def modules_md(manifest_path: Path) -> str:
    man = json.load(open(manifest_path))
    lines = [
        "# Module inventory", "",
        "This table describes the modules and submodules in the supplied build manifest. "
        "Check `module_manifest.json` in your run for revisions, dependencies, change descriptions "
        "and sources. See [profile selection](OMAN_LOCALIZATION.md#what-the-two-profiles-cover) "
        "and [tuning rules](../config/epidemiology/module_tuning.yaml).", "",
        "States and distinct condition codes describe the JSON definitions. "
        "They do not count patients or visits. Disabled entries are placeholders. "
        "The native Java care module has no JSON state counts.", "",
        "| Module | Base | Action | Kind | States | Condition codes |",
        "|---|---|---|---|---:|---:|",
    ]
    for rel, spec in sorted(man.items()):
        codes = len(spec["condition_codes"]) if "condition_codes" in spec else "—"
        lines.append(f"| `{rel}` | {spec.get('base', 'oman')} | {spec['action']} | "
                     f"{spec.get('kind', 'native')} | {spec.get('state_count', '—')} | {codes} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    mp = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/manual/module_manifest.json"
    # Never infer the reference profile from the names of unrelated past runs.
    if len(sys.argv) > 1 or mp.is_file():
        (ROOT / "docs" / "MODULES.md").write_text(modules_md(mp), encoding="utf-8")
        print(f"Updated docs/MODULES.md from {mp}")
    else:
        print("No manual build. Run python -m omansynth build to refresh the module inventory.")
    (ROOT / "docs" / "PARAMETERS.md").write_text(parameters_md(), encoding="utf-8")
    print("Updated docs/PARAMETERS.md")
