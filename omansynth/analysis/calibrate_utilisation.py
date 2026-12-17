"""Fit the use of services to the MOH Annual Health Report 2025.

Two steps, each a few simulated cohorts (docs/UTILISATION.md lists target and source per factor):

1. Without the outpatient morbidity modules: fit births by age of mother (``fertility_<age>``),
   dental visits (``dental_visits``), the injectable share of contraception
   (``birth_spacing``), injuries (``injuries``), otitis media (``otitis_media``), acute
   bronchitis (``lower_respiratory``) and progression to end-stage kidney disease
   (``end_stage_kidney``), and measure the episodes the disease modules
   already produce (config/calibration/outpatient_existing.csv).
2. With the modules: fit, per specialist clinic, the referred share of first visits
   (``referral_<clinic>``, to the referrals of Figure 7-12), the specialist visits per referral
   (``followup_<clinic>``) and the share of pathway patients it follows (``pathway_<clinic>``),
   both to the visits of the clinic; visits without a diagnosis (``outpatient_non_curative``)
   to all clinic visits per Omani; the share seen in accident and emergency
   (``outpatient_emergency``); and misuse of opioids (``addiction``) when the cohorts are large
   enough.

Factors and measured rates are staged under build/ and written to config/calibration only when
the fit has finished.
"""
from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path

import pandas as pd

from ..build.modules import load_factors
from ..build.morbidity import EXISTING, _owners, load_spec
from ..paths import BUILD, CALIBRATION
from . import care_delivery, utilisation
from .calibrate import _write

# The tables the fit reads; the others are deleted after each cohort to save disk.
TABLES = ["patients", "encounters", "encounter_services", "conditions", "referrals"]
GYNAE = "Gynaecology Clinics"
EMERGENCY = "Accident & Emergency Clinics"
MERGED = {"paediatric_surgery": "general_surgery"}     # not printed separately
# Largest referral factor.  The referred share of a diagnosis is a clinical assumption
# (`refer` in outpatient_morbidity.yaml); the fit may scale a clinic's shares up to this much.
# A department whose printed referrals cannot be reached that way is left short and reported.
REFERRAL_MAX = 3.5


def _cohort(cfg) -> str:
    from ..paths import ROOT
    from ..pipeline import run  # local import to avoid a cycle
    out = Path(cfg.output_dir)
    out = out if out.is_absolute() else ROOT / out
    try:
        run(cfg)
    except ValueError as error:
        # A record that fails the quality screen stops a production run.  A fitting cohort only
        # supplies rates: it is kept, and the failure is reported with the round.
        if "quality checks failed" not in str(error):
            raise
    (out / "care_events.ndjson").unlink(missing_ok=True)
    return str(out)


def _quality(paths: list[Path], tag: str) -> None:
    """Report the records of the fitting cohorts that the quality screen rejects."""
    import json
    rules: dict = {}
    failed = 0
    for path in paths:
        summary = json.loads((path / "validation" / "quality_summary.json").read_text())
        failed += bool(summary["errors"])
        issues = pd.read_csv(path / "validation" / "quality_issues.csv", dtype=str, usecols=["SEVERITY", "RULE"])
        for rule, n in issues[issues["SEVERITY"] == "error"]["RULE"].value_counts().items():
            rules[rule] = rules.get(rule, 0) + int(n)
    print(f"[utilisation] {tag} quality screen: {failed} of {len(paths)} cohorts with errors {rules or ''}",
          flush=True)


def _mean(dicts: list[dict]) -> dict:
    keys = {k for d in dicts for k in d}
    return {k: sum(d.get(k, 0.0) for d in dicts) / len(dicts) for k in keys}


def _by_clinic(frame: pd.DataFrame, people: int) -> dict:
    return (frame["SERVICE"].map(lambda s: MERGED.get(s, s)).value_counts() / people).to_dict()


def _pooled(outs: list[Path], year: int) -> dict:
    """Rates per person averaged over equally sized cohorts."""
    parts: dict[str, list] = {}
    for out in outs:
        m = utilisation.measure(out, year)
        _, clinic = care_delivery.outpatient(out, str(year))
        rule = clinic["ROUTING_RULE"]
        one = {
            "visits": {**m["visits_per_person"], "total": m["visits_per_person_total"],
                       "births": m["births_per_1000"], "substance_use": m["substance_use_visits_per_person"],
                       "dialysis_sessions": m["dialysis_sessions_per_person"],
                       "dialysis_patients": m["dialysis_patients_per_100k"]},
            "asfr": m["asfr"],
            "services": _by_clinic(clinic, m["patients"]),
            "pathway": _by_clinic(clinic[rule.str.startswith("pathway")], m["patients"]),
            "referred": _by_clinic(clinic[rule.str.startswith("referral")], m["patients"]),
            "referrals": {MERGED.get(k, k): v for k, v in m["referrals_per_person"].items()},
            "emergency_added": {"n": float(((clinic["SERVICE"] == "emergency")
                                            & rule.str.startswith("reason")).sum()) / m["patients"]},
            "illness": utilisation.morbidity_table(out, year).set_index("item")["ratio"].to_dict(),
        }
        if "general_surgery" in m["referrals_per_person"] and "paediatric_surgery" in m["referrals_per_person"]:
            one["referrals"]["general_surgery"] = m["referrals_per_person"]["general_surgery"] + \
                m["referrals_per_person"]["paediatric_surgery"]
        for k, v in one.items():
            parts.setdefault(k, []).append(v)
    return {k: _mean(v) for k, v in parts.items()}


def calibrate(cfg, iterations: int = 3, seeds=(401, 402), damping: float = 0.8,
              factors_path: Path | None = None, first_step: bool = True, workers: int = 1,
              first_iterations: int = 3) -> dict:
    from concurrent.futures import ProcessPoolExecutor
    factors_path = Path(factors_path or cfg.factors_file or CALIBRATION / "factors.yaml")
    if cfg.scope != "omani":
        raise ValueError("The utilisation targets are per Omani resident")
    factors = load_factors(factors_path)
    targets = utilisation.report_targets()
    # The report covers a calendar year: fit the last complete one, as the reports do.
    year = care_delivery.report_year(cfg.reference_date)
    BUILD.mkdir(exist_ok=True)
    working = BUILD / "factors_in_progress.yaml"
    staged = working.with_name("outpatient_existing.csv")     # read by the pipeline during the fit
    if EXISTING.exists():
        shutil.copy(EXISTING, staged)
    history = []
    people = cfg.population * len(seeds)

    def cohorts(values: dict, tag: str) -> list[Path]:
        _write(working, values, note=f"utilisation fit, {tag} (in progress)")
        jobs = []
        for seed in seeds:
            c = copy.deepcopy(cfg)
            c.seed = seed
            c.validate, c.dashboard, c.formats, c.csv_files = False, False, ["csv"], TABLES
            c.factors_file = str(working)
            c.output_dir = str(Path("build") / f"calib_use_{seed}")
            # The fit's own folder: a cohort that crashed leaves it without a run summary,
            # and the pipeline refuses to write into such a folder.
            shutil.rmtree(BUILD / f"calib_use_{seed}", ignore_errors=True)
            jobs.append(c)
        if workers <= 1:
            paths = [Path(_cohort(c)) for c in jobs]
        else:
            with ProcessPoolExecutor(max_workers=workers) as pool:
                paths = [Path(p) for p in pool.map(_cohort, jobs)]
        _quality(paths, tag)
        return paths

    def put(key: str, new: float, target: float, simulated: float, tag: str, low: float, high: float):
        old = factors.get(key, 1.0)
        factors[key] = float(round(min(high, max(low, new)), 4))
        history.append({"iteration": tag, "key": key, "ratio": round(target / simulated, 4) if simulated else None,
                        "old": old, "new": factors[key]})
        print(f"[utilisation] {tag} {key:26s} report={target:8.4f} simulated={simulated:8.4f} "
              f"{old:.4f} -> {factors[key]:.4f}", flush=True)

    def move(key: str, target: float, simulated: float, tag: str, low=0.02, high=5.0, events=None):
        """Multiply the factor by (target / simulated) ^ damping, at most fourfold a round.
        Nothing moves when the report implies fewer than 20 ``events`` in the cohorts: that
        would be fitting noise."""
        old = factors.get(key, 1.0)
        if (target * people if events is None else events) < 20:
            print(f"[utilisation] {tag} {key:26s} report={target:8.4f} simulated={simulated:8.4f} "
                  f"{old:.4f} kept (too few events)", flush=True)
            return
        step = min(4.0, max(0.25, (target / simulated) ** damping)) if simulated > 0 else 4.0
        put(key, old * step, target, simulated, tag, low, high)

    # ---- step 1: without the morbidity modules ------------------------------------
    for it in range(1, first_iterations + 1) if first_step else ():
        outs = cohorts({**factors, "outpatient_morbidity": 0.0}, f"step 1.{it}")
        got = _pooled(outs, year)
        v, t = got["visits"], targets["visits_per_person"]
        print(f"[utilisation] 1.{it} births per 1,000: {v['births']:.2f} (report {targets['births_per_1000']})",
              flush=True)
        for low in utilisation.FERTILE:
            # about 4% of the cohort are women of one band; five years of births are counted
            move(f"fertility_{low}", targets["asfr"][low], got["asfr"].get(low, 0.0), f"1.{it}",
                 low=0.001, high=40.0, events=targets["asfr"][low] * people * 0.04 * 5)
        move("dental_visits", t["Dental Clinics"], v.get("Dental Clinics", 0), f"1.{it}", high=1.0)
        # Birth-spacing visits: first fewer injections (four visits a year), then longer use of
        # the same method before a new consultation.
        spacing = (t["Birth Spacing Clinics"], v.get("Birth Spacing Clinics", 0), f"1.{it}")
        if factors.get("birth_spacing", 1.0) > 0.0501 or spacing[1] < spacing[0]:
            move("birth_spacing", *spacing, low=0.05, high=1.0)
        else:
            old = factors.get("birth_spacing_review", 1.0)
            put("birth_spacing_review", old * (spacing[1] / spacing[0]) ** damping, *spacing, 1.0, 6.0)
        move("injuries", 1.0, got["illness"]["Injuries"], f"1.{it}", events=1e9)
        move("otitis_media", 1.0, got["illness"]["Otitis media"], f"1.{it}", events=1e9)
        move("lower_respiratory", 1.0, got["illness"]["Lower respiratory infections"], f"1.{it}", events=1e9)
        move("end_stage_kidney", targets["dialysis_patients_per_100k"], v["dialysis_patients"], f"1.{it}",
             low=0.05, high=3.0, events=targets["dialysis_patients_per_100k"] * people / 1e5)
        utilisation.existing_rates(outs, year).to_csv(staged, index=False)
    # ---- step 2: with the modules ---------------------------------------------------
    factors["outpatient_morbidity"] = 1.0
    factors.setdefault("outpatient_emergency", 1.0)
    factors.setdefault("outpatient_non_curative", 0.1)
    classified = utilisation.classified_episodes_per_omani()
    ref = load_spec()["settings"]["referral"]
    department = {clinics[0]: name for name, clinics in utilisation.DEPARTMENTS.items()}
    for sid in sorted(set(_owners().values())):
        factors.setdefault(f"followup_{sid}", float(ref["visits"]))
    for it in range(1, iterations + 1):
        outs = cohorts(factors, f"step 2.{it}")
        got = _pooled(outs, year)
        v, t = got["visits"], targets["visits_per_person"]
        print(f"[utilisation] 2.{it} dialysis: sessions {v['dialysis_sessions']:.4f} "
              f"(report {targets['dialysis_sessions_per_person']:.4f}), patients per 100k "
              f"{v['dialysis_patients']:.1f} (report {targets['dialysis_patients_per_100k']:.1f})", flush=True)
        move("addiction", targets["substance_use_visits_per_person"], v["substance_use"],
             f"2.{it}", low=0.0005, high=1.0)
        network = json.loads((outs[0] / "care_network.json").read_text(encoding="utf8"))
        scored, printed = care_delivery.reported_specialist(network)
        total = sum(printed.values())
        wanted: dict[str, float] = {}
        for sid, n in printed.items():        # a clinic's share of the medical and surgical visits
            key = MERGED.get(sid, sid)
            wanted[key] = wanted.get(key, 0.0) + t[care_delivery.MEDICAL_SURGICAL] * n / total
        wanted["obgyn"] = t[GYNAE]
        for sid, target in sorted(wanted.items()):
            visits = got["services"].get(sid, 0.0)
            mine, path = got["referred"].get(sid, 0.0), got["pathway"].get(sid, 0.0)
            other = visits - mine - path
            grow = 1.0
            if sid in department:      # referred share of first visits -> referrals of Figure 7-12
                goal = targets["referrals_per_person"][department[sid]]
                old = factors.get(f"referral_{sid}", 1.0)
                move(f"referral_{sid}", goal, got["referrals"].get(sid, 0.0), f"2.{it}", low=0.1, high=REFERRAL_MAX)
                grow = factors.get(f"referral_{sid}", 1.0) / old
            elif mine * people >= 30 and mine >= 0.3 * visits:
                # No printed referrals for this clinic: the visits per referral keep their
                # default and the referred share is fitted to the visits of the clinic.  A
                # clinic that referrals cannot fill (other work is missing in the cohort) is
                # left short rather than filled by referring most first visits.
                old = factors.get(f"referral_{sid}", 1.0)
                need = max(0.0, target - other - path)
                put(f"referral_{sid}", old * min(4.0, max(0.25, 1 + damping * (need / mine - 1))),
                    target, visits, f"2.{it}", 0.1, REFERRAL_MAX)
                mine *= factors[f"referral_{sid}"] / old
            if sid in department and mine * people >= 30:
                # specialist visits per referral -> visits of the clinic
                old = factors.get(f"followup_{sid}", ref["visits"])
                need = target - other - path
                new = old * (1 + damping * (need / (mine * grow) - 1))
                put(f"followup_{sid}", new, target, visits, f"2.{it}", 1.0, float(ref["max_visits"]) - 1)
                # what the referred patients will bring with the new values
                mine = mine * grow * factors[f"followup_{sid}"] / old
            if path * people >= 30:    # pathway patients take what is left of the clinic's visits
                old = factors.get(f"pathway_{sid}", 1.0)
                need = max(0.0, target - other - mine)
                put(f"pathway_{sid}", old * (1 + damping * (need / path - 1)), target, visits,
                    f"2.{it}", 0.02, 1.0)
        # Visits without a diagnosis close the gap to all clinic visits per Omani.
        old = factors["outpatient_non_curative"]
        new = old + damping * (targets["visits_per_person_total"] - v["total"]) / classified
        put("outpatient_non_curative", new, targets["visits_per_person_total"], v["total"], f"2.{it}", 0.0, 2.0)
        if got["emergency_added"]["n"] > 0:
            old = factors["outpatient_emergency"]
            gap = t[EMERGENCY] - v.get(EMERGENCY, 0)
            put("outpatient_emergency", old * (1 + damping * gap / got["emergency_added"]["n"]),
                t[EMERGENCY], v.get(EMERGENCY, 0), f"2.{it}", 0.1, 8.0)
    _write(factors_path, factors, note=f"utilisation fit: {iterations} iterations, {len(seeds)} cohorts of "
                                       f"{cfg.population} (seeds {min(seeds)}-{max(seeds)}), damping {damping}")
    if staged.exists():
        shutil.copy(staged, EXISTING)
        staged.unlink()
    working.unlink(missing_ok=True)
    hist = factors_path.parent / "calibration_history.csv"
    pd.DataFrame(history).to_csv(hist, mode="a", header=not hist.exists(), index=False)
    return factors
