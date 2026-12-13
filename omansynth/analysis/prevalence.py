"""Compute age/sex-specific prevalence from Synthea CSV output."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

BMI_LOINC = "39156-5"


def to_dt(s: pd.Series) -> pd.Series:
    """Parse Synthea dates / ISO timestamps to tz-naive datetimes."""
    return pd.to_datetime(s, utc=True, errors="coerce", format="mixed").dt.tz_localize(None)


def run_metadata(csv_dir: Path) -> dict:
    summary = Path(csv_dir).parent / "run_summary.json"
    return json.loads(summary.read_text()) if summary.is_file() else {}


def snapshot_matches(csv_dir: Path, reference: pd.Timestamp) -> bool:
    """Truth flags describe the final simulation day, with no dated history.

    For standalone CSVs without run metadata, assume the supplied date is the
    snapshot date, as when running validation before the summary is written.
    """
    snapshot = run_metadata(csv_dir).get("reference_date")
    return not snapshot or pd.Timestamp(snapshot).date() == reference.date()


def attained_age(birth, ref):
    """Completed birthdays as of the reference date."""
    pending = (birth.dt.month > ref.month) | (
        (birth.dt.month == ref.month) & (birth.dt.day > ref.day))
    return ref.year - birth.dt.year - pending.astype(int)


class Cohort:
    """Living patients at the reference date with lazily-loaded measures."""

    def __init__(self, csv_dir: Path, reference_date: str):
        self.dir = Path(csv_dir)
        self.ref = pd.Timestamp(reference_date).normalize()
        # The generator ends at the next UTC midnight, exclusive.
        self.end = self.ref + pd.Timedelta(days=1)
        p = pd.read_csv(self.dir / "patients.csv", usecols=["Id", "BIRTHDATE", "DEATHDATE",
                                                            "GENDER", "RACE", "ETHNICITY"])
        p = p[p["DEATHDATE"].isna() | (to_dt(p["DEATHDATE"]) >= self.end)]
        bd = to_dt(p["BIRTHDATE"])
        p = p.assign(AGE=attained_age(bd, self.ref))
        p = p[p["AGE"] >= 0]
        self.patients = p.set_index("Id")
        self._conditions = None
        self._truth = None
        self._bmi = None

    # -- loaders ---------------------------------------------------------------
    @property
    def conditions(self) -> pd.DataFrame:
        if self._conditions is None:
            c = pd.read_csv(self.dir / "conditions.csv", usecols=["START", "STOP", "PATIENT",
                                                                  "CODE"], dtype={"CODE": str})
            c["START"] = to_dt(c["START"])
            c["STOP"] = to_dt(c["STOP"])
            self._conditions = c[c["START"] < self.end]
        return self._conditions

    @property
    def truth(self) -> pd.DataFrame:
        if self._truth is None:
            path = self.dir / "ground_truth_attributes.csv"
            self._truth = (pd.read_csv(path, dtype=str).set_index("PATIENT")
                           if path.exists() and snapshot_matches(self.dir, self.ref)
                           else pd.DataFrame())
        return self._truth

    @property
    def bmi(self) -> pd.Series:
        if self._bmi is None:
            chunks = []
            for ch in pd.read_csv(self.dir / "observations.csv",
                                  usecols=["DATE", "PATIENT", "CODE", "VALUE"],
                                  dtype={"CODE": str, "VALUE": str}, chunksize=2_000_000):
                chunks.append(ch[ch["CODE"] == BMI_LOINC])
            o = pd.concat(chunks)
            o["DATE"] = to_dt(o["DATE"])
            o = o[o["DATE"] < self.end].sort_values("DATE")
            self._bmi = pd.to_numeric(o.groupby("PATIENT")["VALUE"].last(), errors="coerce")
        return self._bmi

    # -- measures --------------------------------------------------------------
    def positive(self, measure: dict) -> pd.Series:
        """Boolean Series indexed by living patient id."""
        idx = self.patients.index
        kind = measure["type"]
        if kind in ("condition", "active"):
            c = self.conditions[self.conditions["CODE"].isin([str(x) for x in measure["codes"]])]
            if kind == "active":
                c = c[c["STOP"].isna() | (c["STOP"] >= self.end)]
            return pd.Series(idx.isin(c["PATIENT"].unique()), index=idx)
        if kind == "truth":
            attributes = measure.get("attributes") or [measure["attribute"]]
            columns = [name.upper() for name in attributes]
            if not set(columns).issubset(self.truth.columns):
                return pd.Series(np.nan, index=idx)
            flags = self.truth[columns].apply(lambda v: v.notna() & (v.str.lower() != "false"))
            return flags.any(axis=1).reindex(idx)
        if kind == "genotype":
            col = measure["attribute"].upper()
            if self.truth.empty or col not in self.truth.columns:
                return pd.Series(np.nan, index=idx)
            v = self.truth[col].reindex(idx)
            return v.isin([str(x) for x in measure["values"]])
        if kind == "bmi":
            b = self.bmi.reindex(idx)
            op, val = measure["op"], float(measure["value"])
            res = {">=": b >= val, ">": b > val, "<": b < val, "<=": b <= val}[op]
            return res.where(b.notna())
        raise ValueError(f"unknown measure type {kind}")

    def prevalence(self, measure: dict, min_age: float = 0, max_age: float = 200,
                   sex: str | None = None) -> tuple[float, int]:
        p = self.patients
        mask = (p["AGE"] >= min_age) & (p["AGE"] <= max_age)
        if sex in ("M", "F"):
            mask &= p["GENDER"] == sex
        pos = self.positive(measure)[mask]
        pos = pos.dropna()
        n = int(len(pos))
        return (float(pos.mean()) * 100 if n else float("nan")), n


def population_pyramid(cohort: Cohort) -> pd.DataFrame:
    bins = list(range(0, 90, 5)) + [200]
    labels = [f"{b}-{b + 4}" for b in range(0, 85, 5)] + ["85+"]
    p = cohort.patients.assign(GROUP=pd.cut(cohort.patients["AGE"], bins=bins, right=False,
                                            labels=labels))
    t = p.groupby(["GROUP", "GENDER"], observed=False).size().unstack(fill_value=0)
    return (t / t.values.sum() * 100).round(3)
