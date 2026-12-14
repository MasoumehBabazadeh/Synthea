"""Epidemiological check dashboard computed *only* from the generated CSV output.

    python -m omansynth dashboard --csv output/csv [--out output/dashboard.html]
                                  [--reference-date YYYYMMDD]

The care panel also reads engine and roster metadata and labels external benchmarks.
For epidemiology,
denominators, prevalences, confidence intervals and distributions are all
calculated from patients.csv, conditions.csv, observations.csv, encounters.csv,
immunizations.csv, allergies.csv (and ground_truth_attributes.csv if present).
The only fixed inputs are the case definitions (which codes identify a
disease) in disease_definitions.py.

Outputs: a self-contained HTML dashboard (no internet needed) and the same
numbers as JSON (+ a flat CSV of the disease table) next to it.
"""
from __future__ import annotations

import datetime as dt
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from .care_dashboard import care_stats
from .quality import valid_hba1c
from .disease_definitions import DISEASES, IMMUNIZATION_GROUPS, MEASURES, TRUTH
from .prevalence import attained_age, run_metadata, snapshot_matches, to_dt as _dt

ADULT_BANDS = [("18-29", 18, 29), ("30-44", 30, 44), ("45-59", 45, 59), ("60+", 60, 200)]
BROAD_BANDS = [("0-4", 0, 4), ("5-14", 5, 14), ("15-49", 15, 49), ("50-59", 50, 59),
               ("60+", 60, 200)]


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h) * 100, min(1.0, c + h) * 100)


def _pct(k, n):
    return round(100.0 * k / n, 2) if n else None


def _r(x, nd=2):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), nd)


class Data:
    """Lazy loader of the CSV tables with the columns the dashboard needs."""

    def __init__(self, csv_dir: Path, reference_date: str | None):
        self.dir = Path(csv_dir)
        p = pd.read_csv(self.dir / "patients.csv", dtype=str, keep_default_na=False)
        self.all_patients = p
        reference_date = reference_date or run_metadata(self.dir).get("reference_date")
        self.ref = (pd.Timestamp(reference_date).normalize() if reference_date
                    else self._infer_reference_date())
        # Include the complete reference day through the next UTC midnight, exclusive.
        self.end = self.ref + pd.Timedelta(days=1)
        self.snapshot_matches = snapshot_matches(self.dir, self.ref)
        p = p.assign(BIRTH=_dt(p["BIRTHDATE"]), DEATH=_dt(p["DEATHDATE"].replace("", None)))
        alive = p["DEATH"].isna() | (p["DEATH"] >= self.end)
        self.deceased = p[~alive]
        p = p[alive].copy()
        p["AGE"] = attained_age(p["BIRTH"], self.ref)
        p = p[p["AGE"] >= 0]
        if p.empty:
            raise ValueError("No living patients at this reference date. Check the run date.")
        self.p = p.set_index("Id")
        self.adults = self.p[self.p["AGE"] >= 18]

    def _infer_reference_date(self) -> pd.Timestamp:
        """Simulation end = latest encounter start in the data."""
        latest = None
        for ch in pd.read_csv(self.dir / "encounters.csv", usecols=["START"], chunksize=1_000_000):
            m = _dt(ch["START"]).max()
            latest = m if latest is None or m > latest else latest
        return latest.normalize() if latest is not None else pd.Timestamp.today().normalize()

    def conditions(self) -> pd.DataFrame:
        if not hasattr(self, "_c"):
            c = pd.read_csv(self.dir / "conditions.csv",
                            usecols=["START", "STOP", "PATIENT", "CODE", "DESCRIPTION"],
                            dtype={"CODE": str, "DESCRIPTION": str})
            c["START"] = _dt(c["START"])
            c["STOP"] = _dt(c["STOP"])
            # A future resolution is unknown at the time of this snapshot.
            c.loc[c["STOP"] >= self.end, "STOP"] = pd.NaT
            self._c = c[(c["START"] < self.end) & c["PATIENT"].isin(self.p.index)]
        return self._c

    def latest_observations(self) -> dict[str, pd.Series]:
        """Latest value per patient for each MEASURES code."""
        if hasattr(self, "_obs"):
            return self._obs
        codes = {m["code"]: k for k, m in MEASURES.items()}
        keep = []
        for ch in pd.read_csv(self.dir / "observations.csv",
                              usecols=lambda k: k in {"DATE", "PATIENT", "CODE", "VALUE", "UNITS"},
                              keep_default_na=False,
                              dtype={"CODE": str, "VALUE": str}, chunksize=2_000_000):
            keep.append(ch[ch["CODE"].isin(codes)])
        o = pd.concat(keep) if keep else pd.DataFrame(columns=["DATE", "PATIENT", "CODE",
                                                               "VALUE"])
        o["DATE"] = _dt(o["DATE"])
        o = o[(o["DATE"] < self.end) & o["PATIENT"].isin(self.p.index)].sort_values("DATE", kind="stable")
        hb = o[o["CODE"] == MEASURES["hba1c"]["code"]]
        failures = hb.index[[not valid_hba1c(r.VALUE, getattr(r, "UNITS", "%"))
                             for r in hb.itertuples()]]
        self.hba1c_screen = {"readings": len(hb), "flagged": len(failures),
                             "patients": int(hb.loc[failures, "PATIENT"].nunique())}
        self.flagged_latest = hb.drop_duplicates("PATIENT", keep="last").loc[
            lambda t: t.index.isin(failures), "PATIENT"]
        # A failed latest test must not silently fall back to an earlier value.
        o.loc[failures, "VALUE"] = ""
        out = {}
        for code, key in codes.items():
            last = o[o["CODE"] == code].groupby("PATIENT")["VALUE"].last()
            out[key] = last if key == "smoking" else pd.to_numeric(last, errors="coerce")
        self._obs = out
        return out


# --------------------------------------------------------------------------- #
# demographics
# --------------------------------------------------------------------------- #
def demographics(d: Data) -> dict:
    p = d.p
    n = len(p)
    labels = [f"{a}-{a + 4}" for a in range(0, 85, 5)] + ["85+"]
    grp = pd.cut(p["AGE"], bins=list(range(0, 90, 5)) + [200], right=False, labels=labels)
    pyr = p.assign(G=grp).groupby(["G", "GENDER"], observed=False).size().unstack(fill_value=0)
    pyramid = [{"group": g, "M": int(pyr.loc[g].get("M", 0)), "F": int(pyr.loc[g].get("F", 0)),
                "M_pct": _pct(int(pyr.loc[g].get("M", 0)), n),
                "F_pct": _pct(int(pyr.loc[g].get("F", 0)), n)} for g in labels]
    broad = []
    for name, lo, hi in BROAD_BANDS:
        sub = p[(p["AGE"] >= lo) & (p["AGE"] <= hi)]
        broad.append({"band": name, "n": len(sub), "pct": _pct(len(sub), n),
                      "M": int((sub["GENDER"] == "M").sum()),
                      "F": int((sub["GENDER"] == "F").sum())})

    def dist(col, frame=p, top=None):
        vc = frame[col].replace("", "unknown").value_counts()
        if top:
            vc = vc.head(top)
        tot = len(frame)
        rows = []
        for k, v in vc.items():
            s = frame[frame[col].replace("", "unknown") == k]
            rows.append({"name": k, "n": int(v), "pct": _pct(int(v), tot),
                         "M": int((s["GENDER"] == "M").sum()),
                         "F": int((s["GENDER"] == "F").sum()),
                         "median_age": _r(s["AGE"].median(), 1)})
        return rows

    marital_map = {"M": "married", "S": "single", "D": "divorced", "W": "widowed",
                   "": "unknown"}
    adults = d.adults.assign(MARITAL_L=d.adults["MARITAL"].map(marital_map).fillna("other"))
    income = pd.to_numeric(p["INCOME"], errors="coerce")
    kpis = {
        "living": n, "deceased_in_file": int(len(d.deceased)),
        "male_pct": _pct(int((p["GENDER"] == "M").sum()), n),
        "sex_ratio_m_per_100f": _r(100 * (p["GENDER"] == "M").sum() /
                                   ((p["GENDER"] == "F").sum() or math.nan), 1),
        "median_age": _r(p["AGE"].median(), 1), "mean_age": _r(p["AGE"].mean(), 1),
        "under5_pct": _pct(int((p["AGE"] < 5).sum()), n),
        "under15_pct": _pct(int((p["AGE"] < 15).sum()), n),
        "age60plus_pct": _pct(int((p["AGE"] >= 60).sum()), n),
        "adults": int(len(d.adults)),
        "dependency_ratio": _r(100 * ((p["AGE"] < 15) | (p["AGE"] >= 65)).sum() /
                               (((p["AGE"] >= 15) & (p["AGE"] < 65)).sum() or math.nan), 1),
        "omani_pct": _pct(int((p["ETHNICITY"].str.lower() == "omani").sum()), n),
        "median_income": _r(income.median(), 0),
    }
    return {"kpis": kpis, "pyramid": pyramid, "broad_age": broad,
            "governorate": dist("COUNTY"), "wilayat": dist("CITY", top=20),
            "nationality": dist("ETHNICITY"), "race": dist("RACE"),
            "marital_adults": dist("MARITAL_L", adults),
            "adult_bands": adult_band_counts(d)}


def adult_band_counts(d: "Data") -> list[dict]:
    """Living adults per age band and sex, with each band's share of all adults
    (T), of adult men (M) and of adult women (F)."""
    a = d.adults
    tot = {"T": len(a), "M": int((a["GENDER"] == "M").sum()), "F": int((a["GENDER"] == "F").sum())}
    rows = []
    for band, lo, hi in ADULT_BANDS:
        s = a[(a["AGE"] >= lo) & (a["AGE"] <= hi)]
        n = {"T": len(s), "M": int((s["GENDER"] == "M").sum()),
             "F": int((s["GENDER"] == "F").sum())}
        rows.append({"band": band, **{f"n_{k}": v for k, v in n.items()},
                     **{f"share_{k}": _pct(v, tot[k]) for k, v in n.items()},
                     "share_of_total_population": _pct(n["T"], len(d.p))})
    return rows


# --------------------------------------------------------------------------- #
# diseases (recorded diagnoses, adults)
# --------------------------------------------------------------------------- #
def _case_ids(cond: pd.DataFrame, definition: dict, active_only: bool = False) -> set:
    c = cond
    mask = pd.Series(False, index=c.index)
    if "codes" in definition:
        mask |= c["CODE"].isin(definition["codes"])
    if "keywords" in definition:
        desc = c["DESCRIPTION"].str.lower().fillna("")
        kw = desc.str.contains("|".join(definition["keywords"]), regex=True)
        if definition.get("require"):
            kw &= desc.str.contains("|".join(definition["require"]), regex=True)
        if definition.get("exclude"):
            kw &= ~desc.str.contains("|".join(definition["exclude"]), regex=True)
        mask |= kw
    sel = c[mask]
    if active_only:
        sel = sel[sel["STOP"].isna()]
    return set(sel["PATIENT"].unique())


def diseases(d: Data) -> list[dict]:
    cond = d.conditions()
    a = d.adults
    rows = []
    for group, items in DISEASES.items():
        for key, label, definition in items:
            ever = _case_ids(cond, definition)
            active = _case_ids(cond, definition, active_only=True)
            pop = a if not definition.get("sex") else a[a["GENDER"] == definition["sex"]]
            n = len(pop)
            k = int(pop.index.isin(ever).sum())
            lo, hi = wilson(k, n)
            row = {"group": group, "key": key, "label": label,
                   "population": "adult " + {"M": "men", "F": "women"}.get(
                       definition.get("sex"), "men & women"),
                   "n_denominator": n, "n_cases": k, "prevalence": _pct(k, n),
                   "ci_low": _r(lo), "ci_high": _r(hi),
                   "active_prevalence": _pct(int(pop.index.isin(active).sum()), n)}
            for sex in ("M", "F"):
                s = pop[pop["GENDER"] == sex]
                row[sex] = _pct(int(s.index.isin(ever).sum()), len(s)) if len(s) else None
            for band, lo_a, hi_a in ADULT_BANDS:
                for sex in ("T", "M", "F"):
                    s = pop[(pop["AGE"] >= lo_a) & (pop["AGE"] <= hi_a)]
                    if sex != "T":
                        s = s[s["GENDER"] == sex]
                    row[f"{band}|{sex}"] = _pct(int(s.index.isin(ever).sum()), len(s)) \
                        if len(s) else None
            rows.append(row)
    return rows


# --------------------------------------------------------------------------- #
# measured risk factors (latest observation, adults)
# --------------------------------------------------------------------------- #
def measured(d: Data) -> dict:
    obs = d.latest_observations()
    a = d.adults
    bmi, sbp, dbp = obs["bmi"], obs["sbp"], obs["dbp"]
    hba1c, chol, smk = obs["hba1c"], obs["chol"], obs["smoking"]
    flagged_hba1c = int(d.flagged_latest.isin(a.index).sum())
    defs = [
        ("underweight", "Underweight (BMI < 18.5)", bmi, lambda v: v < 18.5),
        ("overweight_obese", "Overweight or obese (BMI ≥ 25)", bmi, lambda v: v >= 25),
        ("obese", "Obese (BMI ≥ 30)", bmi, lambda v: v >= 30),
        ("severe_obese", "Severely obese (BMI ≥ 40)", bmi, lambda v: v >= 40),
        ("raised_bp", "Raised BP (last SBP ≥ 140 or DBP ≥ 90)",
         pd.concat([sbp.rename("s"), dbp.rename("d")], axis=1),
         lambda v: (v["s"] >= 140) | (v["d"] >= 90)),
        ("hba1c_diabetic", "HbA1c ≥ 6.5% (tested adults)", hba1c,
         lambda v: v >= 6.5),
        ("hba1c_prediabetic", "HbA1c 5.7-6.4% (tested adults)", hba1c,
         lambda v: (v >= 5.7) & (v < 6.5)),
        ("chol_raised", "Cholesterol ≥ 190 mg/dL (tested)", chol,
         lambda v: v >= 190),
        ("current_smoker", "Current smoker (last status)", smk,
         lambda v: v.str.lower().str.contains("smokes|smoker", regex=True)
         & ~v.str.lower().str.contains("never|ex-|former", regex=True)),
    ]
    rows = []
    for key, label, series, rule in defs:
        if isinstance(series, pd.DataFrame):
            s = series.reindex(a.index).dropna(how="all")
        else:
            s = series.reindex(a.index).dropna()
        pos = rule(s) if len(s) else pd.Series(dtype=bool)
        sub = a.loc[s.index]
        row = {"key": key, "label": label, "n_measured": int(len(s)),
               "coverage_pct": _pct(len(s), len(a)),
               "prevalence": _pct(int(pos.sum()), len(s))}
        lo, hi = wilson(int(pos.sum()), len(s))
        row["ci_low"], row["ci_high"] = _r(lo), _r(hi)
        for sex in ("M", "F"):
            m = sub["GENDER"] == sex
            row[sex] = _pct(int(pos[m.values].sum()), int(m.sum()))
        for band, lo_a, hi_a in ADULT_BANDS:
            for sex in ("T", "M", "F"):
                m = (sub["AGE"] >= lo_a) & (sub["AGE"] <= hi_a)
                if sex != "T":
                    m &= sub["GENDER"] == sex
                row[f"{band}|{sex}"] = _pct(int(pos[m.values].sum()), int(m.sum()))
        rows.append(row)
    # anthropometric distributions
    bmi_tab = []
    for band, lo_a, hi_a in ADULT_BANDS:
        for sex in ("M", "F"):
            ids = a[(a["AGE"] >= lo_a) & (a["AGE"] <= hi_a) & (a["GENDER"] == sex)].index
            v = bmi.reindex(ids).dropna()
            bp_s = sbp.reindex(ids).dropna()
            bmi_tab.append({"band": band, "sex": sex, "n": int(len(v)),
                            "mean": _r(v.mean(), 1), "sd": _r(v.std(), 1),
                            "p25": _r(v.quantile(.25), 1), "median": _r(v.median(), 1),
                            "p75": _r(v.quantile(.75), 1),
                            "mean_sbp": _r(bp_s.mean(), 1)})
    hist_edges = list(range(14, 52, 2))
    v = bmi.reindex(a.index).dropna()
    hist = []
    for sex in ("M", "F"):
        vs = v[a.loc[v.index, "GENDER"] == sex].clip(upper=hist_edges[-1] - 0.01)
        counts, _ = np.histogram(vs, bins=hist_edges)
        hist.append({"sex": sex, "counts": [int(c) for c in counts]})
    return {"rows": rows, "bmi_table": bmi_tab, "flagged_hba1c": flagged_hba1c,
            "hba1c_screen": d.hba1c_screen,
            "bmi_hist": {"edges": hist_edges, "series": hist}}


# --------------------------------------------------------------------------- #
# ground truth, children, utilisation, allergies
# --------------------------------------------------------------------------- #
def truth_vs_recorded(d: Data) -> list[dict]:
    path = d.dir / "ground_truth_attributes.csv"
    if not d.snapshot_matches or not path.exists():
        return []
    gt = pd.read_csv(path, dtype=str).set_index("PATIENT")
    a = d.adults
    cond = d.conditions()
    defs = {k: dfn for items in DISEASES.values() for k, _, dfn in items}
    rows = []
    for label, col, key in TRUTH:
        if col not in gt.columns:
            continue
        v = gt[col].reindex(a.index)
        true_ids = set(v[v.notna() & (v.str.lower() != "false")].index)
        rec = _case_ids(cond, defs[key]) & set(a.index)
        n = len(a)
        undx = len(true_ids - rec)
        rows.append({"label": label, "true_prevalence": _pct(len(true_ids), n),
                     "recorded_prevalence": _pct(len(rec), n),
                     "true_and_recorded": _pct(len(true_ids & rec), n),
                     "undiagnosed": _pct(undx, n),
                     "undiagnosed_share_of_true": _pct(undx, len(true_ids)) if true_ids else None,
                     "n_true": len(true_ids)})
    return rows


def children(d: Data) -> dict:
    p = d.p
    kids = p[(p["AGE"] >= 2) & (p["AGE"] <= 5)]
    out = {"n_children_2_5": int(len(kids)), "coverage": []}
    path = d.dir / "immunizations.csv"
    if path.exists() and len(kids):
        im = pd.read_csv(path, usecols=["DATE", "PATIENT", "CODE"], dtype={"CODE": str})
        im = im[im["PATIENT"].isin(kids.index) & (_dt(im["DATE"]) < d.end)].copy()
        im["CODE"] = im["CODE"].str.lstrip("0").replace("", "0")
        for label, (codes, doses) in IMMUNIZATION_GROUPS.items():
            cs = [c.lstrip("0") for c in codes]
            cnt = im[im["CODE"].isin(cs)].groupby("PATIENT").size()
            k = int((cnt.reindex(kids.index).fillna(0) >= doses).sum())
            out["coverage"].append({"vaccine": label, "pct": _pct(k, len(kids)), "n": k})
    cond = d.conditions()
    ped = []
    for lo, hi, name in ((0, 4, "0-4"), (5, 11, "5-11"), (12, 17, "12-17")):
        sub = p[(p["AGE"] >= lo) & (p["AGE"] <= hi)]
        ped.append({"band": name, "n": int(len(sub)),
                    "asthma": _pct(int(sub.index.isin(_case_ids(cond, {"codes": [
                        "195967001", "233678006"]})).sum()), len(sub)),
                    "ida": _pct(int(sub.index.isin(_case_ids(cond, {"codes": ["87522002"]}))
                                    .sum()), len(sub)),
                    "sct": _pct(int(sub.index.isin(_case_ids(cond, {"codes": ["16402000"]}))
                                    .sum()), len(sub)),
                    "g6pd": _pct(int(sub.index.isin(_case_ids(cond, {"codes": ["62403005"]}))
                                     .sum()), len(sub))})
    out["paediatric"] = ped
    return out


def utilisation(d: Data) -> dict:
    start = d.end - pd.DateOffset(years=1)
    counts, per_class = 0, {}
    for ch in pd.read_csv(d.dir / "encounters.csv", usecols=["START", "PATIENT",
                                                            "ENCOUNTERCLASS"],
                          chunksize=1_000_000):
        t = _dt(ch["START"])
        ch = ch[(t >= start) & (t < d.end) & ch["PATIENT"].isin(d.p.index)]
        counts += len(ch)
        for k, v in ch["ENCOUNTERCLASS"].value_counts().items():
            per_class[k] = per_class.get(k, 0) + int(v)
    n = len(d.p)
    rows = [{"class": k, "per_person_year": _r(v / n, 2), "n": v}
            for k, v in sorted(per_class.items(), key=lambda kv: -kv[1])]
    return {"window": f"{start.date()} to {d.ref.date()}",
            "per_person_year": _r(counts / n, 2), "by_class": rows}


def allergies(d: Data) -> dict:
    path = d.dir / "allergies.csv"
    if not path.exists():
        return {}
    al = pd.read_csv(path, usecols=["START", "PATIENT", "CATEGORY", "DESCRIPTION"], dtype=str)
    al = al[al["PATIENT"].isin(d.p.index) & (_dt(al["START"]) < d.end)]
    n = len(d.p)
    rows = []
    for cat, g in al.groupby(al["CATEGORY"].fillna("unspecified")):
        rows.append({"category": cat, "pct_all_ages": _pct(g["PATIENT"].nunique(), n)})
    top = (al.groupby("DESCRIPTION")["PATIENT"].nunique().sort_values(ascending=False)
           .head(10))
    return {"any_pct": _pct(al["PATIENT"].nunique(), n), "by_category": rows,
            "top": [{"allergen": k, "pct": _pct(int(v), n)} for k, v in top.items()]}


# --------------------------------------------------------------------------- #
# assemble
# --------------------------------------------------------------------------- #
def compute(csv_dir: Path, reference_date: str | None = None) -> dict:
    d = Data(csv_dir, reference_date)
    coverage = d.dir.parent / "localization" / "coverage.json"
    local = json.loads(coverage.read_text()) if coverage.exists() else None
    if local and (local["reference_date"] != str(d.ref.date()) or local["n"] != len(d.p)):
        local = None
    report = d.dir.parent / "validation" / "validation_prevalence.csv"
    validation_meta = report.with_name("validation_summary.json")
    report_date = (json.loads(validation_meta.read_text()).get("reference_date")
                   if validation_meta.exists() else None)
    if local and report.is_file() and (not report_date or pd.Timestamp(report_date) == d.ref):
        from .validate import score
        targets = pd.read_csv(report).dropna(subset=["simulated"])
        if not targets.empty:
            local["fit"] = score(targets)
            local["targets"] = json.loads(targets.sort_values(
                "abs_error_pp", ascending=False).to_json(orient="records"))
    care = care_stats(d.dir, d.p.index, d.ref)
    if care and (d.p.ETHNICITY != "omani").any():
        care["targets"] = dict(care["targets"], visits=None)
    if care and not d.snapshot_matches:
        care["hidden"] = None
    quality_file = d.dir.parent / "validation" / "quality_summary.json"
    quality = json.loads(quality_file.read_text()) if quality_file.is_file() else {}
    if quality.get("reference_date") != str(d.ref.date()):
        quality = {}
    out = {"quality": quality, "localization": local, "meta": {"source": Path(csv_dir).name,
                    "reference_date": str(d.ref.date()),
                    "generated": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "adult_definition": "living patients aged 18+ at the reference date",
                    "prevalence_definition": "condition recorded on or before the reference "
                    "date (lifetime diagnosed). Active conditions had no stop by the end of that day."},
           "care": care,
           "demographics": demographics(d),
           "diseases": diseases(d),
           "measured": measured(d),
           "truth": truth_vs_recorded(d),
           "children": children(d),
           "utilisation": utilisation(d),
           "allergies": allergies(d),
           "definitions": {g: [{"key": k, "label": l, **dfn} for k, l, dfn in items]
                           for g, items in DISEASES.items()}}
    return out


def write_dashboard(csv_dir: Path, out_html: Path | None = None,
                    reference_date: str | None = None) -> Path:
    csv_dir = Path(csv_dir)
    out_html = Path(out_html) if out_html else csv_dir.parent / "dashboard" / \
        "epidemiology_dashboard.html"
    out_html.parent.mkdir(parents=True, exist_ok=True)
    stats = compute(csv_dir, reference_date)
    out_html.with_suffix(".json").write_text(json.dumps(stats, indent=1, allow_nan=False))
    pd.DataFrame(stats["diseases"]).to_csv(out_html.with_name("disease_prevalence_adults.csv"),
                                           index=False)
    template = (Path(__file__).parent / "dashboard_template.html").read_text(encoding="utf-8")
    html = template.replace("/*__DATA__*/null", json.dumps(stats, separators=(",", ":")).replace("<", "\\u003c"))
    out_html.write_text(html, encoding="utf-8")
    return out_html
