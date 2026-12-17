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


def provider_tables(csv_dir: Path, network_file: Path) -> dict:
    """Make providers.csv and organizations.csv describe the care that was exported.

    The engine counts an encounter for the clinician it first picked; the care network then
    moves the encounter to the clinic that owns it.  Counts are therefore taken from the
    encounter and procedure tables, and placeholder organisations and clinicians that no
    exported record refers to are dropped.
    """
    network = json.loads(network_file.read_text(encoding="utf8"))
    enc = pd.read_csv(csv_dir / "encounters.csv", dtype=str, keep_default_na=False,
                      usecols=["Id", "ORGANIZATION", "PROVIDER", "TOTAL_CLAIM_COST"])
    seen = enc["PROVIDER"].value_counts()
    visits = enc["ORGANIZATION"].value_counts()
    revenue = pd.to_numeric(enc["TOTAL_CLAIM_COST"], errors="coerce").groupby(enc["ORGANIZATION"]).sum()
    acts = pd.read_csv(csv_dir / "procedures.csv", dtype=str, usecols=["ENCOUNTER"])
    done = acts["ENCOUNTER"].map(enc.set_index("Id")["PROVIDER"]).value_counts()
    used = set(seen.index)
    for name in ("referrals", "care_team_members"):
        if (csv_dir / f"{name}.csv").exists():
            used.update(pd.read_csv(csv_dir / f"{name}.csv", dtype=str, keep_default_na=False,
                                    usecols=["PROVIDER"])["PROVIDER"])
    prov = pd.read_csv(csv_dir / "providers.csv", dtype=str, keep_default_na=False)
    prov = prov[prov["Id"].isin(used)].copy()
    prov["ENCOUNTERS"] = prov["Id"].map(seen).fillna(0).astype(int)
    prov["PROCEDURES"] = prov["Id"].map(done).fillna(0).astype(int)
    prov["ROLE"] = prov["SPECIALITY"].map(network["titles"]).fillna(prov["SPECIALITY"])
    prov.sort_values(["ORGANIZATION", "SPECIALITY", "Id"]).to_csv(csv_dir / "providers.csv", index=False)
    facility = {f["name"]: f for f in network["facilities"]}
    org = pd.read_csv(csv_dir / "organizations.csv", dtype=str, keep_default_na=False)
    org = org[org["Id"].isin(set(prov["ORGANIZATION"]) | set(visits.index))].copy()
    org["UTILIZATION"] = org["Id"].map(visits).fillna(0).astype(int)
    org["REVENUE"] = org["Id"].map(revenue).fillna(0).round(2)
    for column, key in (("FACILITY_LEVEL", "level"), ("GOVERNORATE", "governorate"),
                        ("WILAYAT", "wilayat"), ("BEDS", "beds"), ("YEAR_OPENED", "opened")):
        org[column] = org["NAME"].map(lambda n: facility.get(n, {}).get(key, "")).fillna("")
    org["YEAR_OPENED"] = org["YEAR_OPENED"].map(lambda v: "" if v == "" else int(v))
    org.sort_values("NAME").to_csv(csv_dir / "organizations.csv", index=False)
    ids = dict(zip(org["NAME"], org["Id"]))
    with open(csv_dir / "facility_clinics.csv", "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow("ORGANIZATION FACILITY FACILITY_LEVEL GOVERNORATE SERVICE SERVICE_NAME "
                   "REPORTED_VISITS_2025 REPORTED_ROW_SHARED ROUTING_WEIGHT WEIGHT_BASIS BEDS "
                   "CLINICIAN_POSTS STAFFED_BY".split())
        for fac in network["facilities"]:
            for sid, s in sorted(fac["services"].items()):
                # Visits are shown only where the report prints them for this institution.
                printed = s["basis"] == "visits"
                w.writerow([ids.get(fac["name"], ""), fac["name"], fac["level"], fac["governorate"],
                            sid, network["services"][sid]["label"],
                            s["visits"] if printed else "",
                            str(bool(s.get("shared_row"))).lower() if printed else "",
                            s["weight"], s["basis"], s["beds"],
                            sum(s.get("posts", {}).values()), s.get("staff_of", "")])
    foreign = sorted(set(org["NAME"]) - set(facility))
    if foreign:
        raise RuntimeError(f"Encounters left at organisations outside the MOH network: {foreign[:5]}")
    return {"organizations": len(org), "clinicians": len(prov),
            "clinicians_by_role": prov["ROLE"].value_counts().sort_index().to_dict(),
            "staffing_scale": network["staffing_scale"]}


def module_referrals(csv_dir: Path, network_path: Path) -> int:
    """Referral records for the patients the outpatient morbidity module referred.

    The module creates the visits (a first visit in general practice, then a new-patient visit
    at the specialist clinic); the referral itself is written here: ordered at the referring
    visit by its clinician, to the clinician of the new-patient visit.  A referral whose first
    specialist visit lies after the end of the simulation has no record.
    """
    import uuid
    from .build.morbidity import load_spec
    cfg = load_spec()["settings"]
    path = csv_dir / "referrals.csv"
    if not path.exists():
        return 0
    enc = pd.read_csv(csv_dir / "encounters.csv", dtype=str, keep_default_na=False,
                      usecols=["Id", "START", "PATIENT", "ORGANIZATION", "PROVIDER", "ENCOUNTERCLASS",
                               "CODE", "REASONCODE"])
    new = cfg["referral"]["new_visit"]
    first = enc[(enc["CODE"] == new["code"]) & (enc["ENCOUNTERCLASS"] == new["class"])
                & (enc["REASONCODE"] != "")].sort_values(["START", "Id"])
    if first.empty:
        return 0
    gp = enc[(enc["CODE"] == cfg["encounter"]["code"]) & (enc["ENCOUNTERCLASS"] == "ambulatory")
             & enc["REASONCODE"].isin(set(first["REASONCODE"]))].sort_values(["START", "Id"])
    pair = pd.merge_asof(
        first.assign(when=pd.to_datetime(first["START"])).sort_values("when"),
        gp.assign(when=pd.to_datetime(gp["START"])).sort_values("when")[
            ["when", "PATIENT", "REASONCODE", "START", "PROVIDER"]].rename(
            columns={"START": "ORDERED", "PROVIDER": "REFERRER"}),
        on="when", by=["PATIENT", "REASONCODE"], direction="backward", allow_exact_matches=False)
    pair = pair[pair["ORDERED"].notna()]
    network = json.loads(Path(network_path).read_text(encoding="utf8"))
    svc = pd.read_csv(csv_dir / "encounter_services.csv", dtype=str, keep_default_na=False,
                      usecols=["ENCOUNTER", "SERVICE"]).set_index("ENCOUNTER")["SERVICE"]
    label = {k: v["label"] for k, v in network["services"].items()}
    role = pd.read_csv(csv_dir / "providers.csv", dtype=str, keep_default_na=False,
                       usecols=["Id", "ROLE"]).set_index("Id")["ROLE"]
    old = pd.read_csv(path, dtype=str, keep_default_na=False)
    rows = pd.DataFrame({
        "Id": [str(uuid.uuid5(uuid.NAMESPACE_OID, "referral:" + e)) for e in pair["Id"]],
        "TEAM": "", "PATIENT": pair["PATIENT"].values, "ORDERED": pair["ORDERED"].values,
        "REFERRER": pair["REFERRER"].values, "PROVIDER": pair["PROVIDER"].values,
        "ROLE": pair["PROVIDER"].map(role).fillna("").values,
        "ORGANIZATION": pair["ORGANIZATION"].values, "REASONCODE": pair["REASONCODE"].values,
        "SERVICE": pair["Id"].map(svc).map(label).fillna("").values,
        "FIRST_VISIT": pair["Id"].values, "STATUS": "seen", "MISSED_COUNT": "0"})
    rows["ORDER_KIND"] = ["follow_up" if a == b else "referral"
                          for a, b in zip(rows["REFERRER"], rows["PROVIDER"])]
    pd.concat([old, rows[old.columns]], ignore_index=True).to_csv(path, index=False)
    return len(rows)


def filter_csv(csv_dir: Path, csv_files) -> None:
    if csv_files == "all" or list(csv_files) == ["all"]:
        return
    keep = {f"{c}.csv" for c in csv_files} | {"ground_truth_attributes.csv",
                                              "ground_truth_conditions.csv"}
    for p in csv_dir.glob("*.csv"):
        if p.name not in keep:
            p.unlink()
