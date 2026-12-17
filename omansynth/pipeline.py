"""End-to-end pipeline: build Oman resources -> run Synthea -> post-process -> validate."""
from __future__ import annotations

import json
import hashlib
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .paths import BUILD, CONFIG, EPI, ROOT
from .build.engine import engine_identity, ensure_jar, ext_jar, run_synthea
from .build.modules import build_modules, load_factors
from .build.overlay import build_overlay
from .build.population import population_profile
from .build.properties import ALL_CSV, write_properties
from . import care, postprocess


@dataclass
class RunConfig:
    population: int = 1000
    seed: int = 2025
    clinician_seed: int = 2025
    scope: str = "omani"
    reference_date: str | None = "20251231"
    include_deceased: bool = False
    years_of_history: int = 0
    output_dir: str = "output"
    java_heap: str = "4g"
    formats: list = field(default_factory=lambda: ["csv"])
    csv_files: object = "all"
    ground_truth: bool = True
    relabel_nationality: bool = True
    care_teams: bool = True
    validate: bool = True
    dashboard: bool = True
    module_source: str = "synthea"
    care_repeat_scale: float | None = None
    # Population the clinician posts are scaled to (the whole cohort when it is generated
    # in batches).  None = this run's population.
    staffing_population: int | None = None
    factors_file: str | None = None

    def __post_init__(self):
        if self.csv_files == ["all"]:
            self.csv_files = "all"
        if self.csv_files != "all":
            tables = set(ALL_CSV) | set(care.TABLES) | {
                "ground_truth_attributes", "ground_truth_conditions", "care_team_encounters",
                "facility_clinics", "sdoh"}
            if not self.csv_files or set(self.csv_files) - tables:
                raise ValueError(f"Invalid CSV selection {self.csv_files}. Use all or table names without .csv")
        if not self.formats or set(self.formats) - {"csv", "fhir", "ccda", "text", "json", "all"}:
            raise ValueError(f"Invalid export formats {self.formats}")
        if self.population < 1 or self.years_of_history < 0:
            raise ValueError("Population must be positive and history years cannot be negative")
        if self.reference_date:
            from datetime import datetime
            if len(self.reference_date) != 8:
                raise ValueError("Expected reference date YYYYMMDD")
            datetime.strptime(self.reference_date, "%Y%m%d")

    @classmethod
    def from_yaml(cls, path: Path | None = None, **overrides) -> "RunConfig":
        cfg = yaml.safe_load(open(path or CONFIG / "pipeline.yaml"))
        merged = {**cfg["run"], **cfg["export"]}
        merged.update({k: v for k, v in overrides.items() if v is not None})
        known = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in merged.items() if k in known})


def ground_truth_attributes() -> list[str]:
    """Every attribute that encodes TRUE status (incl. undiagnosed) or genotype."""
    attrs = ["hypertension", "hypertension_dx", "diabetes", "prediabetes", "oman_dm_detected",
             "diabetes_stage", "smoker", "alcoholic", "ckd",
             "oman_parental_consanguinity", "oman_hbb_genotype", "oman_hba_genotype",
             "oman_g6pd_status"]
    for key, spec in yaml.safe_load(open(EPI / "chronic_conditions.yaml")).items():
        a = spec.get("attribute", key)
        attrs += [a, f"{a}_dx"]
    for key in yaml.safe_load(open(EPI / "cancers.yaml"))["generated"]:
        attrs += [key, f"{key}_dx"]
    for key, spec in yaml.safe_load(open(EPI / "vendor_modules.yaml")).items():
        if not spec.get("keep_upstream_onset"):
            attrs.append(f"oman_true_{key}")
    attrs += ["oman_sickle_cell_trait", "oman_sickle_cell_trait_dx", "oman_sickle_cell_disease",
              "oman_sickle_cell_disease_dx", "oman_beta_thal_trait", "oman_beta_thal_trait_dx",
              "oman_beta_thal_major", "oman_beta_thal_major_dx", "oman_alpha_thal_trait",
              "oman_alpha_thal_trait_dx", "oman_hbh_disease", "oman_g6pd_deficiency",
              "oman_g6pd_deficiency_dx"]
    seen, out = set(), []
    for a in attrs:
        if a not in seen:
            seen.add(a)
            out.append(a)
    return out


def build(cfg: RunConfig, workdir: Path) -> tuple[Path, Path]:
    ensure_jar()
    overlay = build_overlay(workdir / "overlay", cfg.scope)
    factors = load_factors(Path(cfg.factors_file) if cfg.factors_file else None)
    # A fit in progress keeps the rates measured for it next to its factors file.
    staged = Path(cfg.factors_file).with_name("outpatient_existing.csv") if cfg.factors_file else None
    manifest = build_modules(workdir / "modules", factors, cfg.module_source,
                             staged if staged and staged.exists() else None)
    (workdir / "applied_factors.json").write_text(json.dumps(factors, sort_keys=True, indent=2))
    (workdir / "population_profile.json").write_text(json.dumps(population_profile(cfg.scope)))
    if cfg.care_teams:
        from .build.network import write_network
        shutil.copy(CONFIG / "care_pathways.json", workdir / "care_pathways.json")
        write_network(workdir / "care_network.json", cfg.staffing_population or cfg.population,
                      factors)
        if cfg.care_repeat_scale is not None:
            scenario = workdir / "care_pathways.json"
            settings = json.loads(scenario.read_text())
            settings["repeat_scale"] = cfg.care_repeat_scale
            scenario.write_text(json.dumps(settings, indent=2))
        manifest["Oman multidisciplinary care"] = {
            "action": "native", "source": "config/care_pathways.json",
            "why": "Diagnosis-triggered specialist referrals and follow-up"}
        manifest["Oman care network"] = {
            "action": "native", "source": "MOH Annual Health Report 2025; config/care_delivery.yaml; "
                                          "config/care_routing",
            "why": "Every encounter is attributed to the MOH clinic and clinician that owns it"}
    with open(workdir / "module_manifest.json", "w") as f:
        json.dump(manifest, f, indent=1, sort_keys=True)
    return overlay, workdir / "modules"


def run(cfg: RunConfig) -> dict:
    t0 = time.time()
    out = Path(cfg.output_dir)
    out = out if out.is_absolute() else ROOT / out
    token = hashlib.sha256(str(out.resolve()).encode()).hexdigest()[:12]
    workdir = BUILD / f"run_{cfg.scope}_{cfg.seed}_{token}"
    if workdir.exists():
        shutil.rmtree(workdir)
    overlay, modules = build(cfg, workdir)
    if not ext_jar().is_file():
        raise RuntimeError("Missing Oman simulation extension. Run java/build.sh.")
    if out.exists() and any(out.iterdir()):
        # Never treat a lone log file or a parent of other runs as disposable.
        if (not (out / "run_summary.json").is_file() or not (out / "engine.json").is_file()
                or any((child / name).is_file() for child in out.iterdir() if child.is_dir()
                       for name in ("run_summary.json", "batches.json"))):
            raise SystemExit(f"--output-dir {out} contains other files or runs. Choose a new folder.")
        shutil.rmtree(out)
    props = write_properties(workdir / "synthea.properties", output_dir=out.resolve(),
                             formats=cfg.formats, csv_files="all",
                             include_deceased=cfg.include_deceased,
                             years_of_history=cfg.years_of_history,
                             ground_truth_attributes=ground_truth_attributes()
                             if cfg.ground_truth else None)
    # Oman smoking cessation dynamics (Lifecycle reads these from the properties)
    tob = yaml.safe_load(open(EPI / "cardiometabolic.yaml"))["tobacco"]
    with open(props, "a") as f:
        f.write(f"lifecycle.quit_smoking.baseline = {tob['quit_probability_per_week']}\n")
        f.write("lifecycle.quit_smoking.timestep_delta = 0.0\n")
    rc = run_synthea(overlay=overlay.resolve(), modules_dir=modules.resolve(),
                     properties=props.resolve(), population=cfg.population, seed=cfg.seed,
                     clinician_seed=cfg.clinician_seed, reference_date=cfg.reference_date,
                     care_pathways=workdir / "care_pathways.json" if cfg.care_teams else None,
                     care_network=workdir / "care_network.json" if cfg.care_teams else None,
                     heap=cfg.java_heap, log_file=out / "synthea_run.log")
    if rc != 0:
        raise RuntimeError(f"Synthea exited with code {rc}; see {out / 'synthea_run.log'}")
    csv_dir = out / "csv"
    summary = {"population": cfg.population, "seed": cfg.seed, "scope": cfg.scope,
               "reference_date": cfg.reference_date, "output": str(out)}
    summary["engine"] = engine_identity()
    summary["module_source"] = cfg.module_source
    shutil.copy(workdir / "applied_factors.json", out / "applied_factors.json")
    shutil.copy(workdir / "population_profile.json", out / "population_profile.json")
    summary["clinician_seed"] = cfg.clinician_seed
    (out / "engine.json").write_text(json.dumps(summary["engine"], indent=2))
    summary["exported_patients"] = care.check_exports(out, cfg)
    if cfg.care_teams:
        shutil.copy(workdir / "care_pathways.json", out / "care_pathways.json")
        shutil.copy(workdir / "care_network.json", out / "care_network.json")
        summary["care"] = care.export_care(out, cfg.formats)
        summary["care"]["roster"] = json.loads((out / "care_roster.json").read_text())
        if summary["care"].get("patients", 0) != summary["exported_patients"]:
            raise RuntimeError("Missing patient care records. Inspect synthea_run.log.")
    if csv_dir.exists() and (csv_dir / "patients.csv").is_file():
        from .analysis.quality import screen
        postprocess.finalize_csv(csv_dir, cfg)
        if cfg.care_teams:
            summary["care"]["network"] = postprocess.provider_tables(
                csv_dir, out / "care_network.json")
            summary["care"]["referred_first_visits"] = postprocess.module_referrals(
                csv_dir, out / "care_network.json")
            # After the provider table describes the exported care: the bridge checks it.
            summary["care"]["team_encounter_links"] = care.link_team_encounters(csv_dir)
        if cfg.reference_date:
            summary["excluded_annual_scores"] = postprocess.separate_future_scores(
                csv_dir, cfg.reference_date)
        summary["quality"] = screen(csv_dir, cfg.reference_date)
        if summary["quality"]["errors"]:
            summary["status"] = "failed_quality_checks"
            (out / "run_summary.json").write_text(json.dumps(summary, indent=2))
            raise ValueError(f"CSV quality checks failed. See {out / 'validation/quality_issues.csv'}")
        if cfg.reference_date:
            from .analysis.localization import summarize
            manifest = json.loads((workdir / "module_manifest.json").read_text())
            summary["localization"] = summarize(out, cfg.reference_date, manifest,
                                                 cfg.scope, cfg.module_source)
        if cfg.validate and cfg.reference_date:
            from .analysis.validate import write_report
            summary["validation"] = write_report(csv_dir, cfg.reference_date, out / "validation",
                                                 cfg.scope)
        if cfg.validate and cfg.reference_date and cfg.care_teams:
            from .analysis.care_delivery import write_report as care_report
            summary["care_delivery"] = care_report(out, cfg.reference_date,
                                                   summary["exported_patients"])
            if cfg.scope == "omani" and not cfg.years_of_history:
                from .analysis.utilisation import write_report as use_report
                summary["utilisation"] = use_report(out, cfg.reference_date)
        if cfg.dashboard:
            from .analysis.dashboard import write_dashboard
            summary["dashboard"] = str(write_dashboard(
                csv_dir, out / "dashboard" / "epidemiology_dashboard.html", cfg.reference_date))
        postprocess.filter_csv(csv_dir, cfg.csv_files)
    shutil.copy(workdir / "module_manifest.json", out / "module_manifest.json")
    summary["seconds"] = round(time.time() - t0, 1)
    with open(out / "run_summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    return summary
