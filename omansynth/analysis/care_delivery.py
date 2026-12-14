"""Compare where the simulated cohort was seen with the MOH Annual Health Report 2025.

Three comparisons, all for the reference year and all expressed as shares so that cohort
size does not matter:

* ``clinic_type``     outpatient visits by clinic type            (report Table 7-9)
* ``specialist_mix``  specialist clinic visits by specialty       (report Tables 7-16 to 7-19)
* ``institution``     outpatient visits by hospitals vs centres   (report Table 7-1)

The report counts every visit to MOH institutions, including non-Omani residents, while the
default cohort is Omani; shares are therefore compared, not volumes.  Nurse, dietitian,
physiotherapy and dialysis sessions are not outpatient clinic visits in these report tables
and are listed separately instead of being scored.
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import pandas as pd

from ..build.network import REPORT

MEDICAL_SURGICAL = "Medical and Surgical Clinics"
CLINIC_TYPE = {
    "gp": "General Practice Clinics", "emergency": "Accident & Emergency Clinics",
    "obgyn": "Gynaecology Clinics", "fertility": "Gynaecology Clinics",
    "antenatal": "Ante & Post-Natal Clinics", "birth_spacing": "Birth Spacing Clinics",
    "child_health": "Child Health, Immunization and Paediatric Clinics",
    "paediatrics": "Child Health, Immunization and Paediatric Clinics",
    "neonatal": "Child Health, Immunization and Paediatric Clinics",
    "dental": "Dental Clinics",
}
# Sessions the report does not count as outpatient clinic visits.
NOT_CLINIC = {"phc_nurse", "hospital_nurse", "dietitian", "physiotherapy", "dialysis",
              "radiology", "critical_care"}
HOSPITAL_LEVELS = {"national_hospital", "governorate_hospital", "wilayat_hospital", "local_hospital"}


def _report_clinic_types() -> dict:
    t = pd.read_csv(REPORT / "opd-utilisation/t7-09_opd_visits_by_clinic_type_governorate.csv")
    t = t[(t["governorate"] == "National Total") & (t["clinic_type"] != "Total")]
    out = Counter()
    for kind, n in zip(t["clinic_type"], t["visits"]):
        out[MEDICAL_SURGICAL if kind in ("Medical Clinics", "Surgical Clinics") else kind] += int(n)
    return dict(out)


def _report_institutions() -> dict:
    t = pd.read_csv(REPORT / "opd-utilisation/t7-01_utilisation_indicators.csv")
    t = t[(t["year"] == 2025) & t["indicator"].str.startswith("Number of outpatient visits at")]
    return {("Hospitals" if "hospitals" in i else "Health centres and extended health centres"): int(v)
            for i, v in zip(t["indicator"], t["value"])}


def _report_visits_per_omani() -> float:
    t = pd.read_csv(REPORT / "opd-utilisation/t7-01_utilisation_indicators.csv")
    t = t[(t["year"] == 2025) & (t["indicator"] == "Mean no. of Omani visits per person")]
    return float(t["value"].iloc[0])


def report_year(reference_date: str) -> int:
    """The last complete calendar year at the reference date.

    The report counts whole years. A cohort cut on 13 December 2026 is compared on its 2025
    records, not on eleven and a half months of 2026.
    """
    year = int(reference_date[:4])
    return year if reference_date[4:8] == "1231" else year - 1


def outpatient(out: Path, year: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Encounters of one year that the report counts as outpatient, and the clinic visits among them."""
    csv_dir = out / "csv"
    enc = pd.read_csv(csv_dir / "encounters.csv", dtype=str, keep_default_na=False,
                      usecols=["Id", "START", "PATIENT", "ENCOUNTERCLASS", "ORGANIZATION"])
    enc = enc[enc["START"].str[:4] == year]
    svc = pd.read_csv(csv_dir / "encounter_services.csv", dtype=str, keep_default_na=False,
                      usecols=["ENCOUNTER", "SERVICE", "CARE_LEVEL", "FACILITY_LEVEL", "ROUTING_RULE"])
    enc = enc.merge(svc, left_on="Id", right_on="ENCOUNTER")
    # Outpatient clinic visits: admissions are excluded, and so are emergency admissions that
    # go straight to a department (labour and obstetric emergencies), which the report counts
    # as inpatient activity.
    opd = enc[(enc["CARE_LEVEL"] != "inpatient")
              & ~((enc["CARE_LEVEL"] == "emergency") & (enc["SERVICE"] != "emergency"))]
    opd = opd.assign(CLINIC_TYPE=opd["SERVICE"].map(lambda s: CLINIC_TYPE.get(s, MEDICAL_SURGICAL)))
    return opd, opd[~opd["SERVICE"].isin(NOT_CLINIC)]


def reported_specialist(network: dict) -> tuple[list, dict]:
    """Medical and surgical specialist clinics, and the visits the report prints for them."""
    scored = [k for k, v in network["services"].items()
              if v["level"] == "specialist" and k != "emergency" and k not in NOT_CLINIC
              and CLINIC_TYPE.get(k, MEDICAL_SURGICAL) == MEDICAL_SURGICAL]
    printed = Counter()
    for f in network["facilities"]:
        for sid, s in f["services"].items():
            if sid in scored and s["basis"] == "visits":     # printed for this institution
                printed[sid] += s["visits"]
    return scored, dict(printed)


def compare(out: Path, reference_date: str) -> pd.DataFrame:
    """One row per compared item: simulated and reported count and share."""
    network = json.loads((out / "care_network.json").read_text(encoding="utf8"))
    opd, clinic = outpatient(out, str(report_year(reference_date)))
    rows = []

    def table(name, simulated: dict, reported: dict, source: str):
        s_total, r_total = sum(simulated.values()), sum(reported.values())
        for item in sorted(set(simulated) | set(reported), key=lambda k: (-reported.get(k, 0), k)):
            s, r = simulated.get(item, 0), reported.get(item, 0)
            rows.append(dict(comparison=name, item=item, simulated_visits=int(s),
                             simulated_share=round(100 * s / s_total, 2) if s_total else None,
                             report_visits=int(r),
                             report_share=round(100 * r / r_total, 2) if r_total else None,
                             source=source))

    table("clinic_type",
          dict(clinic["CLINIC_TYPE"].value_counts()),
          _report_clinic_types(), "Table 7-9")
    # Specialist mix: clinics with visits printed in Tables 7-16 to 7-19.
    labels = {k: v["label"] for k, v in network["services"].items()}
    scored, printed = reported_specialist(network)
    # Children's surgical outpatients are not printed separately from general surgery.
    labels["paediatric_surgery"] = labels["general_surgery"]
    special = clinic[clinic["SERVICE"].isin(scored)]
    table("specialist_mix", dict(special["SERVICE"].map(labels).value_counts()),
          {labels[k]: v for k, v in printed.items()}, "Tables 7-16 to 7-19")
    table("institution",
          dict(clinic["FACILITY_LEVEL"].map(
              lambda lv: "Hospitals" if lv in HOSPITAL_LEVELS
              else "Health centres and extended health centres").value_counts()),
          _report_institutions(), "Table 7-1")
    table("not_scored_sessions", dict(opd[opd["SERVICE"].isin(NOT_CLINIC)]["SERVICE"].map(labels)
                                      .value_counts()), {}, "not an outpatient clinic visit in the report")
    df = pd.DataFrame(rows)
    df["difference_pp"] = (df["simulated_share"] - df["report_share"]).round(2)
    return df


def score(df: pd.DataFrame) -> dict:
    """Total variation distance (half the summed absolute share difference) per comparison."""
    out = {}
    for name, part in df[df["comparison"] != "not_scored_sessions"].groupby("comparison"):
        part = part.fillna(0)
        out[name] = round(float((part["simulated_share"] - part["report_share"]).abs().sum() / 2), 2)
    return out


def write_report(out: Path, reference_date: str, patients: int) -> dict:
    df = compare(out, reference_date)
    folder = out / "validation"
    folder.mkdir(parents=True, exist_ok=True)
    df.to_csv(folder / "care_delivery.csv", index=False, quoting=csv.QUOTE_MINIMAL)
    scored = df[df["comparison"] == "clinic_type"]["simulated_visits"].sum()
    year = report_year(reference_date)
    people = out / "csv" / "patients.csv"
    if people.exists():
        # People born after the compared year are in the export but had no part in that year.
        born = pd.read_csv(people, dtype=str, usecols=["BIRTHDATE"])["BIRTHDATE"].str[:4].astype(int)
        patients = int((born <= year).sum())
    result = {"reference_year": str(year),
              "share_mismatch_pp": score(df),
              "outpatient_clinic_visits_per_person": round(float(scored) / patients, 2) if patients else None,
              "report_visits_per_omani": _report_visits_per_omani(),
              "report": str(folder / "care_delivery.csv")}
    (folder / "care_delivery.json").write_text(json.dumps(result, indent=2))
    return result


def pool(root: Path, folders: list[str]) -> dict:
    """Sum the per-partition comparison tables of a batch run and score the total."""
    parts = [pd.read_csv(root / f / "validation" / "care_delivery.csv") for f in folders]
    keys = ["comparison", "item", "source"]
    df = pd.concat(parts).groupby(keys, as_index=False, sort=False).agg(
        simulated_visits=("simulated_visits", "sum"), report_visits=("report_visits", "first"),
        report_share=("report_share", "first"))
    total = df.groupby("comparison")["simulated_visits"].transform("sum")
    df["simulated_share"] = (100 * df["simulated_visits"] / total).round(2)
    df["difference_pp"] = (df["simulated_share"] - df["report_share"]).round(2)
    (root / "validation").mkdir(exist_ok=True)
    df.to_csv(root / "validation" / "care_delivery.csv", index=False)
    return {"share_mismatch_pp": score(df), "report": str(root / "validation" / "care_delivery.csv")}
