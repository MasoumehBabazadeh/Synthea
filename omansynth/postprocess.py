"""Post-processing of Synthea CSV output for the Oman dataset."""
from __future__ import annotations

import csv
import json
from datetime import datetime
import tempfile
from pathlib import Path

import pandas as pd
import yaml

from .paths import EPI, ROOT

RACE_TO_LABEL = {"white": "arab", "native": "arab", "asian": "asian", "black": "black",
                 "hawaiian": "other", "other": "other"}
RACE_TO_NATIONALITY = {"white": "omani"}


def relabel_nationality(csv_dir: Path) -> None:
    """Synthea race was used as a nationality carrier; write nationality labels."""
    path = csv_dir / "patients.csv"
    p = pd.read_csv(path, dtype=str, keep_default_na=False)
    race = p["RACE"].str.lower()
    p["ETHNICITY"] = race.map(RACE_TO_NATIONALITY).fillna("non_omani")
    p["RACE"] = race.map(RACE_TO_LABEL).fillna("other")
    p.to_csv(path, index=False)


def omani_naming(csv_dir: Path) -> None:
    """Apply Omani naming conventions.

    * middle name = father's given name (always a male name);
    * women keep their own family name after marriage (no maiden-name change);
    * the SSN column carries an 8-digit Omani civil number.
    """
    import hashlib
    names = yaml.safe_load(open(ROOT / "data" / "reference" / "omani_names.yml"))["male"]
    path = csv_dir / "patients.csv"
    p = pd.read_csv(path, dtype=str, keep_default_na=False)
    pick = lambda pid: names[int(hashlib.md5(pid.encode()).hexdigest(), 16) % len(names)]
    p["MIDDLE"] = p["Id"].map(pick)
    # Omani civil number (8 digits) instead of a US SSN; passports/driver
    # licences use the same identifier space
    p["SSN"] = p["Id"].map(lambda pid: str(10_000_000 + int(hashlib.sha1(pid.encode())
                                                            .hexdigest(), 16) % 89_999_999))
    married = p["MAIDEN"].str.len() > 0
    p.loc[married, "LAST"] = p.loc[married, "MAIDEN"]
    p["MAIDEN"] = ""
    p.to_csv(path, index=False)


def truth_map() -> dict[str, dict]:
    """disease key -> {truth attribute, EHR condition codes}."""
    m = {
        "hypertension": {"truth": "HYPERTENSION", "codes": ["59621000"]},
        "type2_diabetes": {"truth": "DIABETES", "codes": ["44054006"]},
        "prediabetes": {"truth": "PREDIABETES", "codes": ["714628002"]},
    }
    for key, spec in yaml.safe_load(open(EPI / "chronic_conditions.yaml")).items():
        m[key] = {"truth": spec.get("attribute", key).upper(),
                  "codes": [str(spec["condition"]["code"])]}
    for key, spec in yaml.safe_load(open(EPI / "cancers.yaml"))["generated"].items():
        m[key] = {"truth": key.upper(), "codes": [str(spec["condition"]["code"])]}
    vend = yaml.safe_load(open(EPI / "vendor_modules.yaml"))
    for key, spec in vend.items():
        if spec.get("keep_upstream_onset"):
            continue
        mod = json.load(open(ROOT / "modules" / "vendor" / "tietai" / f"{key}.json"))
        codes = [c["code"] for s in mod["states"].values() if s.get("type") == "ConditionOnset"
                 and s.get("assign_to_attribute") for c in s.get("codes", [])[:1]]
        m[key] = {"truth": f"OMAN_TRUE_{key.upper()}", "codes": codes[:1]}
    g = yaml.safe_load(open(EPI / "genetics.yaml"))["codes"]
    m.update({
        "sickle_cell_trait": {"truth": "OMAN_SICKLE_CELL_TRAIT", "codes": [g["sickle_cell_trait"]["code"]]},
        "sickle_cell_disease": {"truth": "OMAN_SICKLE_CELL_DISEASE",
                                "codes": [g["sickle_cell_disease"]["code"], g["sickle_beta_thal"]["code"]]},
        "beta_thalassemia_trait": {"truth": "OMAN_BETA_THAL_TRAIT", "codes": [g["beta_thal_trait"]["code"]]},
        "beta_thalassemia_major": {"truth": "OMAN_BETA_THAL_MAJOR", "codes": [g["beta_thal_major"]["code"]]},
        "alpha_thalassemia_trait": {"truth": "OMAN_ALPHA_THAL_TRAIT", "codes": [g["alpha_thal"]["code"]]},
        "g6pd_deficiency": {"truth": "OMAN_G6PD_DEFICIENCY", "codes": [g["g6pd_deficiency"]["code"]]},
    })
    return m


def ground_truth_long(csv_dir: Path) -> None:
    """Tidy table: one row per patient x condition with TRUE and RECORDED status."""
    gt_path = csv_dir / "ground_truth_attributes.csv"
    if not gt_path.exists():
        return
    gt = pd.read_csv(gt_path, dtype=str).set_index("PATIENT")
    cond = pd.read_csv(csv_dir / "conditions.csv", usecols=["PATIENT", "CODE", "START"],
                       dtype={"CODE": str})
    first = cond.groupby(["PATIENT", "CODE"])["START"].min()
    rows = []
    for key, spec in truth_map().items():
        if spec["truth"] not in gt.columns:
            continue
        col = gt[spec["truth"]]
        true_ids = set(col[col.notna() & (col.str.lower() != "false")].index)
        dx = first[first.index.get_level_values("CODE").isin(spec["codes"])]
        dx_first = dx.groupby(level="PATIENT").min()
        ids = set(true_ids) | set(dx_first.index)
        for pid in ids:
            rows.append((pid, key, pid in true_ids, pid in dx_first.index,
                         dx_first.get(pid, "")))
    out = pd.DataFrame(rows, columns=["PATIENT", "CONDITION", "TRUE_STATUS",
                                      "RECORDED_IN_EHR", "FIRST_RECORDED"])
    out["UNDIAGNOSED"] = out["TRUE_STATUS"] & ~out["RECORDED_IN_EHR"]
    out.sort_values(["CONDITION", "PATIENT"]).to_csv(csv_dir / "ground_truth_conditions.csv",
                                                      index=False)


def separate_future_scores(csv_dir: Path, reference_date: str) -> int:
    """Keep birthday-dated annual scores outside the visible record until due.

    Synthea CSVExporter checks the wall clock instead of the simulation cutoff.
    Only undated-by-encounter annual burden rows are eligible for separation.
    The original rows remain available for inspection alongside the audit.
    """
    cutoff = datetime.strptime(reference_date, "%Y%m%d").date().isoformat()
    with (csv_dir / "patients.csv").open(newline="") as f:
        ends = {r["Id"]: min(cutoff, r["DEATHDATE"] or cutoff) for r in csv.DictReader(f)}
    if cutoff.endswith("-12-31") and all(end == cutoff for end in ends.values()):
        return 0
    source = csv_dir / "observations.csv"
    report = csv_dir.parent / "validation" / "excluded_annual_scores.csv"
    count = 0
    with tempfile.TemporaryDirectory(dir=csv_dir) as tmp:
        visible, held = Path(tmp) / "visible", Path(tmp) / "held"
        with source.open(newline="") as f, visible.open("w", newline="") as out, \
                held.open("w", newline="") as extra:
            reader = csv.DictReader(f)
            keep = csv.DictWriter(out, fieldnames=reader.fieldnames)
            defer = csv.DictWriter(extra, fieldnames=reader.fieldnames)
            keep.writeheader()
            defer.writeheader()
            for r in reader:
                if (not r["ENCOUNTER"] and r["CODE"] in {"QALY", "DALY", "QOLS"}
                        and r["PATIENT"] in ends and r["DATE"][:10] > ends[r["PATIENT"]]):
                    defer.writerow(r)
                    count += 1
                else:
                    keep.writerow(r)
        if count:
            report.parent.mkdir(exist_ok=True)
            held.replace(report)
            visible.replace(source)
    return count


def finalize_csv(csv_dir: Path, cfg) -> None:
    if cfg.relabel_nationality:
        relabel_nationality(csv_dir)
        omani_naming(csv_dir)
    ground_truth_long(csv_dir)


def filter_csv(csv_dir: Path, csv_files) -> None:
    if csv_files == "all":
        return
    keep = {f"{c}.csv" for c in csv_files} | {"ground_truth_attributes.csv",
                                              "ground_truth_conditions.csv"}
    for p in csv_dir.glob("*.csv"):
        if p.name not in keep:
            p.unlink()
