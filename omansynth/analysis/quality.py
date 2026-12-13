"""Row-level checks for OmanSynth CSV exports. Never modify input tables."""
from __future__ import annotations

import csv
from collections import Counter, defaultdict
from datetime import datetime, timezone
from functools import lru_cache
import json
from math import isfinite
from pathlib import Path

from ..data_prep.population import MAX_AGE
from .prevalence import run_metadata

# Broad engineering review bands in the units produced by the pinned exporter.
# They are deliberately distinct from healthy ranges and diagnostic thresholds.
BANDS = {
    "4548-4": ("%", 3, 20), "39156-5": ("kg/m2", 10, 80),
    "8302-2": ("cm", 25, 250), "29463-7": ("kg", 0.3, 400),
    "8480-6": ("mm[Hg]", 35, 300), "8462-4": ("mm[Hg]", 15, 200),
    "8867-4": ("/min", 20, 280), "9279-1": ("/min", 4, 100),
    "8310-5": ("Cel", 28, 43), "2708-6": ("%", 40, 100),
    "18262-6": ("mg/dL", 1, 700), "2085-9": ("mg/dL", 1, 200),
    "2093-3": ("mg/dL", 30, 1000), "2571-8": ("mg/dL", 10, 5000),
    "2160-0": ("mg/dL", 0.1, 20), "38483-4": ("mg/dL", 0.1, 20),
    "2339-0": ("mg/dL", 15, 1200), "2345-7": ("mg/dL", 15, 1200),
    "2951-2": ("mmol/L", 100, 180), "2947-0": ("mmol/L", 100, 180),
    "2823-3": ("mmol/L", 1, 10), "6298-4": ("mmol/L", 1, 10),
    "718-7": ("g/dL", 2, 25), "4544-3": ("%", 5, 75),
}
SCORES = {"72514-3": 10, "38208-5": 10, "55758-7": 6, "70274-6": 21, "QOLS": 1}
PAIRS = {"8480-6", "8462-4", "8302-2", "29463-7", "39156-5", "2160-0", "38483-4"}
COSTS = {"BASE_COST", "TOTALCOST", "BASE_ENCOUNTER_COST", "TOTAL_CLAIM_COST",
         "PAYER_COVERAGE", "HEALTHCARE_EXPENSES", "INSURANCE_COSTS", "COVERED_COSTS"}


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("nan")


def valid_hba1c(value, unit="%"):
    expected, low, high = BANDS["4548-4"]
    return unit == expected and low <= number(value) <= high


@lru_cache(maxsize=8192)
def instant(value):
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return stamp.astimezone(timezone.utc).replace(tzinfo=None) if stamp.tzinfo else stamp
    except (ValueError, AttributeError):
        return None


def age(birth, end):
    return end.year - birth.year - ((end.month, end.day) < (birth.month, birth.day))


def rows(folder, table):
    with (folder / f"{table}.csv").open(encoding="utf-8-sig", newline="") as f:
        for n, row in enumerate(csv.DictReader(f), 2):
            if None in row or None in row.values():
                raise ValueError(f"Malformed record in {table}.csv at row {n}")
            yield n, row


class Audit:
    def __init__(self, folder, reference, writer):
        self.folder = folder
        self.ref = datetime.strptime(reference, "%Y%m%d").date()
        self.writer = writer
        self.counts = Counter()
        self.severity = Counter()
        self.people = defaultdict(set)
        self.checked = Counter()
        self.patients = {}
        self.encounters = {}
        self.certificates = set()
        self.panels = {}
        self.ages = []
        self.hb = []
        self.hb_flagged = set()
        self.zero_expenses = True
        self.numeric = self.banded = 0

    def read(self, table):
        self.checked[table] = 0
        for n, r in rows(self.folder, table):
            self.table, self.row, self.record = table, n, r
            self.checked[table] += 1
            self.pid = r["Id"] if table == "patients" else r.get("PATIENT", r.get("PATIENT_ID"))
            if table != "patients" and self.pid not in self.patients:
                self.flag("unknown_patient")
            for field in COSTS.intersection(r):
                cost = number(r[field])
                if not isfinite(cost) or cost < 0:
                    self.flag("invalid_cost", field + "=" + r[field])
            yield r

    def flag(self, rule, value=None, severity="error"):
        r = self.record
        self.counts[rule] += 1
        self.severity[severity] += 1
        self.people[rule].add(self.pid)
        visit = r.get("ENCOUNTER", r["Id"] if self.table == "encounters" else "")
        self.writer.writerow([severity, rule, self.table, self.row, self.pid, visit,
                              r.get("DATE", r.get("START", "")), r.get("CODE", ""),
                              r.get("VALUE", "") if value is None else value, r.get("UNITS", "")])

    def demographics(self):
        for r in self.read("patients"):
            if not self.pid or self.pid in self.patients:
                self.flag("duplicate_or_empty_patient_id")
            birth, death = instant(r["BIRTHDATE"]), instant(r["DEATHDATE"])
            if not birth or birth.date() > self.ref:
                self.flag("invalid_birthdate", r["BIRTHDATE"])
            if r["DEATHDATE"] and (not death or death.date() > self.ref or (birth and death < birth)):
                self.flag("invalid_deathdate", r["DEATHDATE"])
            end = death.date() if death else self.ref
            dob = birth.date() if birth else None
            years = age(dob, end) if dob else None
            if years is not None:
                self.ages.append(years)
                if not 0 <= years <= MAX_AGE:
                    self.flag("age_outside_profile", years)
            self.patients[self.pid] = dob, end, years, r["GENDER"]
        if not self.patients:
            raise ValueError("Empty patients.csv")
        if (self.folder / "sdoh.csv").exists():
            seen = set()
            for r in self.read("sdoh"):
                if self.pid not in self.patients:
                    continue
                _, end, years, sex = self.patients[self.pid]
                if self.pid in seen:
                    self.flag("duplicate_sdoh")
                seen.add(self.pid)
                if r["AS_OF"] != end.isoformat():
                    self.flag("sdoh_date_mismatch", r["AS_OF"])
                if number(r["AGE"]) != years:
                    self.flag("sdoh_age_mismatch", r["AGE"])
                if r["SEX"] != sex:
                    self.flag("sdoh_sex_mismatch", r["SEX"])
            for pid in self.patients.keys() - seen:
                self.pid, self.record, self.row = pid, {}, ""
                self.flag("missing_sdoh")

    def events(self, table):
        for r in self.read(table):
            start = instant(r.get("DATE", r.get("START")))
            stop = instant(r.get("STOP"))
            if not start:
                self.flag("invalid_start", r.get("DATE", r.get("START")))
            if r.get("STOP") and (not stop or (start and stop < start)):
                self.flag("invalid_stop", r["STOP"])
            years = None
            if start and self.pid in self.patients:
                dob, end, _, _ = self.patients[self.pid]
                if dob:
                    years = age(dob, start.date())
                    if start.date() < dob:
                        self.flag("before_birth")
                # Certification can legitimately occur after death. Keep the
                # snapshot bound and require the dedicated encounter + code.
                cert = ((table == "encounters" and r.get("CODE") == "308646001")
                        or (table == "observations" and r["CODE"] == "69453-9"
                            and r["ENCOUNTER"] in self.certificates))
                if start.date() > end and (not cert or start.date() > self.ref):
                    self.flag("after_death_or_snapshot")
            if table == "encounters":
                if r.get("CODE") == "308646001":
                    self.certificates.add(r["Id"])
                if not r["Id"] or r["Id"] in self.encounters:
                    self.flag("duplicate_or_empty_encounter_id")
                if not r["STOP"]:
                    self.flag("missing_encounter_stop")
                self.encounters[r["Id"]] = self.pid, start, stop
                continue
            visit = r["ENCOUNTER"]
            if not visit and table == "observations" and r["CODE"] in {"QALY", "QOLS", "DALY"}:
                pass
            elif visit not in self.encounters:
                self.flag("unknown_encounter")
            else:
                owner, first, last = self.encounters[visit]
                if owner != self.pid:
                    self.flag("encounter_patient_mismatch")
                if start and first and last and not first.date() <= start.date() <= last.date():
                    self.flag("outside_visit_day", severity="review")
            if table == "observations":
                self.measurement(r, years)

    def measurement(self, r, years):
        code, unit, value = r["CODE"], r["UNITS"], number(r["VALUE"])
        if code == "4548-4":
            self.hb.append(value)
            if not valid_hba1c(value, unit):
                self.hb_flagged.add(self.pid)
        if r["TYPE"] != "numeric":
            if code in BANDS or code in SCORES:
                self.flag("expected_numeric")
            return
        self.numeric += 1
        if not isfinite(value):
            self.flag("invalid_number")
            return
        if unit == "%" and not 0 <= value <= 100:
            self.flag("invalid_percentage")
        if code in SCORES and not 0 <= value <= SCORES[code]:
            self.flag("invalid_score")
        if code not in BANDS:
            return
        self.banded += 1
        expected, low, high = BANDS[code]
        if code == "8310-5" and unit == "[degF]":
            value, unit = (value - 32) / 1.8, "Cel"
        if unit != expected:
            self.flag("unexpected_unit")
            return
        if value <= 0 or (code == "4548-4" and not valid_hba1c(value, unit)):
            self.flag("invalid_hba1c" if code == "4548-4" else "nonpositive_measurement")
        elif not low <= value <= high:
            self.flag("extreme_measurement", severity="review")
        if years is not None and years >= 18:
            if ((code == "39156-5" and value < 13) or (code == "8302-2" and value < 120)
                    or (code == "29463-7" and value < 30)):
                self.flag("adult_size", severity="review")
        if code in PAIRS:
            key = self.pid, r["ENCOUNTER"], r["DATE"]
            panel = self.panels.setdefault(key, {})
            panel[code] = value
            if code in ("8480-6", "8462-4") and "8480-6" in panel and "8462-4" in panel:
                if panel["8480-6"] <= panel["8462-4"]:
                    self.flag("inverted_bp", f"{panel['8480-6']}/{panel['8462-4']}")
            if code in ("8302-2", "29463-7", "39156-5") and panel.get("8302-2", 0) > 0 \
                    and "29463-7" in panel and "39156-5" in panel:
                calc = panel["29463-7"] / (panel["8302-2"] / 100) ** 2
                if abs(calc - panel["39156-5"]) > 1:
                    self.flag("inconsistent_bmi", f"{panel['39156-5']} vs {calc:.1f}")
            if code in ("2160-0", "38483-4") and "2160-0" in panel and "38483-4" in panel:
                if abs(panel["2160-0"] - panel["38483-4"]) > 1:
                    self.flag("creatinine_disagreement", severity="review")

    def run(self):
        self.demographics()
        for table in ("encounters", "conditions", "medications", "procedures", "observations",
                      "immunizations", "allergies", "devices", "careplans", "supplies",
                      "imaging_studies"):
            if table in ("encounters", "observations") or (self.folder / f"{table}.csv").exists():
                self.events(table)
        if (self.folder / "patient_expenses.csv").exists():
            for r in self.read("patient_expenses"):
                if number(r["INSURANCE_COSTS"]) != 0 or number(r["HEALTHCARE_EXPENSES"]) != 0:
                    self.zero_expenses = False
        warnings = ["Synthetic data for technical evaluation. Clinical performance requires independent validation.",
                    "Claim costs use model units. Household spending in OMR cannot be inferred."]
        if self.checked["patient_expenses"] and self.zero_expenses:
            warnings.append("Every patient expense and insurance cost in this export is zero.")
        if self.hb_flagged:
            warnings.append("HbA1c failed the model checks. Review the original observations.")
        return dict(reference_date=self.ref.isoformat(), errors=self.severity["error"],
                    review=self.severity["review"], counts=dict(self.counts),
                    affected_patients={k: len(v) for k, v in self.people.items()},
                    checked=dict(self.checked), max_age=max(self.ages, default=None),
                    numeric=self.numeric, numeric_with_bands=self.banded,
                    hba1c_readings=len(self.hb), hba1c_below_one_percent=sum(v < 1 for v in self.hb),
                    hba1c_patients_flagged=len(self.hb_flagged),
                    patient_expense_rows=self.checked["patient_expenses"], warnings=warnings)


def screen(csv_dir: Path, reference_date=None, out=None) -> dict:
    out = out or csv_dir.parent / "validation"
    ref = reference_date or run_metadata(csv_dir).get("reference_date") or "20251231"
    out.mkdir(parents=True, exist_ok=True)
    with (out / "quality_issues.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow("SEVERITY RULE TABLE ROW PATIENT ENCOUNTER DATE CODE VALUE UNITS".split())
        result = Audit(csv_dir, ref, writer).run()
    (out / "quality_summary.json").write_text(json.dumps(result, indent=2))
    return result


def audit(path: Path, reference_date=None, out=None) -> dict:
    """Recheck an existing CSV directory, run or complete batch without regenerating."""
    manifest = path / "batches.json"
    if not manifest.exists():
        return screen(path / "csv" if (path / "csv").is_dir() else path, reference_date, out)
    batch = json.loads(manifest.read_text())
    if (batch["status"] != "complete" or batch["living"] != batch["requested_living"]
            or not batch["partitions"]):
        raise ValueError("Incomplete batch. Audit individual CSV directories instead.")
    out = out or path / "validation"
    counts, checked = Counter(), Counter()
    summary = {"errors": 0, "review": 0, "partitions": {}}
    for part in batch["partitions"]:
        name = part["folder"]
        if Path(name).name != name or not name.startswith("part_") or name in summary["partitions"]:
            raise ValueError("Invalid or duplicate batch partition")
        result = screen(path / name / "csv", reference_date or batch["reference_date"], out / name)
        if result["checked"]["patients"] != part["exported"]:
            raise ValueError(f"Patient count disagrees with manifest in {name}")
        counts.update(result["counts"])
        checked.update(result["checked"])
        summary["partitions"][name] = {k: result[k] for k in ("errors", "review", "max_age")}
        for k in ("errors", "review"):
            summary[k] += result[k]
    summary.update(counts=dict(counts), checked=dict(checked))
    (out / "quality_summary.json").write_text(json.dumps(summary, indent=2))
    return summary
