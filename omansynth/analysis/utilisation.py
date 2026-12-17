"""Use of MOH services per Omani resident: what the Annual Health Report 2025 gives and what
a simulated cohort shows.

The report counts everyone seen in MOH institutions; the cohort is Omani.  Figures are put on
a per-Omani basis with printed numbers: Omanis make 5.1 visits a year per person and non-Omanis
0.3, 4.3% of visits (Table 7-1), by sex and age in Table 7-2.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from ..build.network import REPORT
from ..paths import EPI
from . import care_delivery

DELIVERY = "183460006"       # Obstetric emergency hospital admission (the delivery encounter)
WINDOW = 3                   # years of new episodes compared with the report (the simulated
                             # COVID-19 wave of 2021 is left out)
COLUMNS = ["comparison", "item", "report_per_omani", "simulated", "ratio", "fitted"]


def _indicator(name: str, year: int = 2025) -> float:
    t = pd.read_csv(REPORT / "opd-utilisation/t7-01_utilisation_indicators.csv")
    t = t[(t["year"] == year) & (t["indicator"] == name)]
    if len(t) != 1:
        raise KeyError(name)
    return float(t["value"].iloc[0])


def _substance_use_visits() -> float:
    """Mental health visits for disorders due to psychoactive substance use, all MOH institutions."""
    t = pd.read_csv(REPORT / "health-domains/11_mental_health.csv")
    t = t[(t["row_group"] == "Mental and behavioural disorders due to psychoactive substance use")
          & (t["row_label"] == "(group total)") & (t["column"] == "Totals") & (t["table_no"] == "8-41")]
    if len(t) != 1:
        raise KeyError("substance use visits")
    return float(t["value"].iloc[0])


def classified_episodes_per_omani() -> float:
    """Classified outpatient episodes a year per Omani (Tables 9-3/9-4 on the Omani age and sex mix)."""
    import re
    from ..build.morbidity import TOTAL, _rows, band_of, report_rates
    people = {}
    for r in _rows("context-other-providers/t1-3_population_age_sex.csv"):
        sex = {"males_no": "M", "females_no": "F"}.get(r["measure"])
        if sex and r["age_group"] != "Total" and r["population"] == "Omani population":
            key = (sex, band_of(int(re.match(r"\d+", r["age_group"]).group())))
            people[key] = people.get(key, 0.0) + float(r["value"])
    rates = report_rates()
    return sum(rates[(TOTAL, s, b)] * n for (s, b), n in people.items()) / sum(people.values())


def omani_population() -> int:
    return int(yaml.safe_load((EPI / "demographics.yaml").read_text())["population_2025"]["omani_total"])


# Figure 7-12 department -> clinics of the care network
DEPARTMENTS = {"OPHTHALMOLOGY": ["ophthalmology"], "ORTHOPEDICS": ["orthopaedics"],
               "GENERAL MEDICINE": ["general_medicine"], "ENT": ["ent"],
               "GENERAL SURGERY": ["general_surgery", "paediatric_surgery"],
               "DERMATOLOGY": ["dermatology"]}
FERTILE = [15, 20, 25, 30, 35, 40, 45]      # start of each five-year age band of mothers


def report_targets() -> dict:
    """Yearly rates per Omani resident implied by the report."""
    from ..build.morbidity import visits_per_person
    per_omani = _indicator("Mean no. of Omani visits per person")
    omani_share = 1 - _indicator("% non-Omani visits") / 100
    types = care_delivery._report_clinic_types()
    total = sum(types.values())
    vital = pd.read_csv(REPORT / "context-other-providers/t1-2_vital_statistics.csv")
    vital = vital[(vital["year"] == 2025) & (vital["nationality"] == "Omani")].set_index("indicator")["value"]
    people = omani_population()
    asfr = yaml.safe_load((EPI / "fertility.yaml").read_text(encoding="utf8"))["asfr_2023"]
    tfr = float(vital["Total Fertility Rate (births per woman 15-49 years)"])
    level = tfr / (5 * sum(asfr.values()) / 1000)
    fig = pd.read_csv(REPORT / "referral-inpatient-procedures/fig7-12_referrals_top_departments_and_hospitals.csv")
    fig = fig[fig["panel"] == "top10_departments_referred_to"].set_index("department_or_hospital")
    return {
        "visits_per_person": {k: per_omani * v / total for k, v in types.items()},
        "visits_per_person_total": per_omani,
        "births_per_1000": float(vital["Crude Birth Rate (per 1000 population)"]),
        "total_fertility_rate": tfr,
        # births per woman per year by age of mother, at the level of the report's fertility rate
        "asfr": {int(a): v / 1000 * level for a, v in asfr.items()},
        # all deliveries in MOH institutions (any nationality) per 1,000 Omanis: an upper bound
        "moh_deliveries_per_1000": _indicator("Total deliveries") / people * 1000,
        # Dialysis is not split by nationality; the non-Omani share of visits is applied.
        "dialysis_sessions_per_person": _indicator("Total number of dialysis sessions") * omani_share / people,
        "dialysis_patients_per_100k": _indicator("No. of patients on dialysis") * omani_share / people * 1e5,
        "substance_use_visits_per_person": _substance_use_visits() * omani_share / people,
        # Referrals by receiving department (Figure 7-12, thousands), same nationality share.
        "referrals_per_person": {
            name: float(fig.loc[name, "referrals_thousands_as_labelled"]) * 1000 * omani_share / people
            for name in DEPARTMENTS},
        # Outpatient visits per Omani by sex and age (Table 7-2): not used for fitting.
        "visits_by_age": {(sex[0], group): v for (nat, sex, group), v in visits_per_person().items()
                          if nat == "Omani" and sex in ("Male", "Female") and group != "Total"},
    }


def measure(out: Path, year: int = 2025, birth_years: int = 5) -> dict:
    """The same rates in a simulated cohort (everyone alive at the reference date)."""
    from ..build.morbidity import AGE_GROUPS
    out = Path(out)
    people = pd.read_csv(out / "csv" / "patients.csv", dtype=str, keep_default_na=False,
                         usecols=["Id", "BIRTHDATE", "GENDER"]).set_index("Id")
    born = people["BIRTHDATE"].str[:4].astype(int)
    # People born after the compared year are in the export but had no part in that year.
    people, born = people[born <= year], born[born <= year]
    n = len(people)
    opd, clinic = care_delivery.outpatient(out, str(year))
    enc = pd.read_csv(out / "csv" / "encounters.csv", dtype=str, keep_default_na=False,
                      usecols=["Id", "START", "PATIENT", "CODE"])
    years = range(year - birth_years + 1, year + 1)
    births = enc[enc["CODE"] == DELIVERY]
    births = births.assign(year=births["START"].str[:4].astype(int))
    births = births[births["year"].isin(years)]
    person_years = sum(int((born <= y).sum()) for y in years)
    # Fertility by age of mother: deliveries and woman-years per five-year band.
    women = born[people["GENDER"] == "F"]
    mother_age = births["year"] - births["PATIENT"].map(born)
    asfr = {}
    for low in FERTILE:
        exposure = sum(int(((y - women >= low) & (y - women < low + 5)).sum()) for y in years)
        asfr[low] = float(((mother_age >= low) & (mother_age < low + 5)).sum()) / exposure if exposure else 0.0
    # Referrals of the year by receiving clinic (pathway referrals and referred first visits).
    referred = {}
    path = out / "csv" / "referrals.csv"
    if path.exists():
        ref = pd.read_csv(path, dtype=str, keep_default_na=False, usecols=["ORDERED", "FIRST_VISIT"])
        ref = ref[(ref["ORDERED"].str[:4] == str(year)) & (ref["FIRST_VISIT"] != "")]
        svc = pd.read_csv(out / "csv" / "encounter_services.csv", dtype=str, keep_default_na=False,
                          usecols=["ENCOUNTER", "SERVICE"]).set_index("ENCOUNTER")["SERVICE"]
        referred = (ref["FIRST_VISIT"].map(svc).value_counts() / n).to_dict()
    # Clinic visits per person by sex and age group (Table 7-2).
    age = int(year) - clinic["PATIENT"].map(born)
    group = age.map(lambda a: next(g for g, lo, hi in AGE_GROUPS if lo <= max(a, 0) < hi))
    seen = pd.DataFrame({"sex": clinic["PATIENT"].map(people["GENDER"]), "group": group}).value_counts()
    age_now = int(year) - born
    base = pd.DataFrame({"sex": people["GENDER"], "group": age_now.map(
        lambda a: next(g for g, lo, hi in AGE_GROUPS if lo <= max(a, 0) < hi))}).value_counts()
    dialysis = opd[opd["SERVICE"] == "dialysis"]
    return {
        "patients": n,
        "visits_per_person": (clinic["CLINIC_TYPE"].value_counts() / n).to_dict(),
        "visits_per_person_total": len(clinic) / n,
        "births_per_1000": 1000 * len(births) / person_years,
        "asfr": asfr,
        "total_fertility_rate": 5 * sum(asfr.values()),
        "dialysis_sessions_per_person": len(dialysis) / n,
        "dialysis_patients_per_100k": 1e5 * dialysis["PATIENT"].nunique() / n,
        "substance_use_visits_per_person": float((opd["SERVICE"] == "addiction").sum()) / n,
        "service_visits_per_person": (opd["SERVICE"].value_counts() / n).to_dict(),
        "referrals_per_person": referred,
        "visits_by_age": {cell: float(seen.get(cell, 0)) / k for cell, k in base.items()},
    }


def table(measured: dict, targets: dict | None = None) -> pd.DataFrame:
    """One row per item; ``fitted`` says whether a factor was fitted to it."""
    targets = targets or report_targets()
    use = "visits and events per person per year"
    rows = [(use, "clinic visits, all", targets["visits_per_person_total"],
             measured["visits_per_person_total"], "yes")]
    fitted_types = {"Accident & Emergency Clinics", "Dental Clinics", "Birth Spacing Clinics"}
    for k, v in sorted(targets["visits_per_person"].items(), key=lambda kv: -kv[1]):
        rows.append((use, k, v, measured["visits_per_person"].get(k, 0.0),
                     "yes" if k in fitted_types else "partly" if "Medical" in k or "Gynae" in k else "no"))
    for k, label, fit in (("dialysis_sessions_per_person", "haemodialysis sessions", "no"),
                          ("dialysis_patients_per_100k", "patients on haemodialysis per 100,000", "yes"),
                          ("substance_use_visits_per_person", "visits for substance use", "yes")):
        rows.append((use, label, targets[k], measured[k], fit))
    on_dialysis = measured["dialysis_patients_per_100k"] / 1e5
    rows.append((use, "haemodialysis sessions per patient per month",
                 targets["dialysis_sessions_per_person"] / (targets["dialysis_patients_per_100k"] / 1e5) / 12,
                 measured["dialysis_sessions_per_person"] / on_dialysis / 12 if on_dialysis else 0.0, "no"))
    births = "births"
    rows.append((births, "births per 1,000 people", targets["births_per_1000"], measured["births_per_1000"], "no"))
    rows.append((births, "total fertility rate", targets["total_fertility_rate"],
                 measured["total_fertility_rate"], "no"))
    rows.append((births, "deliveries in MOH institutions per 1,000 Omanis (all nationalities)",
                 targets["moh_deliveries_per_1000"], measured["births_per_1000"], "no"))
    for low in FERTILE:
        rows.append((births, f"births per woman per year, mothers {low}-{low + 4}",
                     targets["asfr"][low], measured["asfr"][low], "yes"))
    for name, clinics in DEPARTMENTS.items():
        rows.append(("referrals per person per year", name.title(), targets["referrals_per_person"][name],
                     sum(measured["referrals_per_person"].get(c, 0.0) for c in clinics), "yes"))
    for (sex, group), v in sorted(targets["visits_by_age"].items()):
        rows.append(("clinic visits per person by sex and age", f"{sex} {group}", v,
                     measured["visits_by_age"].get((sex, group), 0.0), "no"))
    df = pd.DataFrame(rows, columns=["comparison", "item", "report_per_omani", "simulated", "fitted"])
    df["ratio"] = (df["simulated"] / df["report_per_omani"]).round(2)
    return df.round(4)


# ---------------------------------------------------------------------------
# Outpatient morbidity (report Tables 9-3 and 9-4)
# ---------------------------------------------------------------------------
def _episodes(out: Path, years: range) -> tuple[pd.DataFrame, pd.Series]:
    """Condition onsets in ``years`` with sex and age band, and person-years per sex and band."""
    from ..build.morbidity import band_of
    people = pd.read_csv(out / "csv" / "patients.csv", dtype=str, keep_default_na=False,
                         usecols=["Id", "BIRTHDATE", "GENDER"]).set_index("Id")
    born = pd.to_datetime(people["BIRTHDATE"])
    exposure = {}
    for y in years:
        age = y - born.dt.year                      # age reached during the year
        alive = age >= 0
        key = pd.DataFrame({"sex": people["GENDER"][alive], "band": age[alive].map(band_of)})
        for cell, n in key.value_counts().items():
            exposure[cell] = exposure.get(cell, 0) + int(n)
    cond = pd.read_csv(out / "csv" / "conditions.csv", dtype=str, keep_default_na=False,
                       usecols=["START", "PATIENT", "CODE", "DESCRIPTION"])
    cond = cond[cond["START"].str[:4].astype(int).isin(years)]
    start = pd.to_datetime(cond["START"].str[:10])
    age = ((start - cond["PATIENT"].map(born)).dt.days // 365.25).clip(lower=0)
    cond = cond.assign(sex=cond["PATIENT"].map(people["GENDER"]), band=age.map(band_of))
    return cond, pd.Series(exposure)


def existing_rates(outs: list[Path], year: int = 2025, window: int = WINDOW) -> pd.DataFrame:
    """Episodes per person-year that the cohort already has for each row of the morbidity
    configuration, by sex and age band (to be run on a cohort without the morbidity module)."""
    from ..build.morbidity import load_spec
    years = range(year - window + 1, year + 1)
    parts = [_episodes(Path(o), years) for o in outs]
    cond = pd.concat([p[0] for p in parts])
    exposure = sum((p[1] for p in parts[1:]), parts[0][1])
    rows = []
    for row in load_spec()["rows"]:
        hit = cond[cond["CODE"].isin(row["existing"])].groupby(["sex", "band"]).size()
        for (sex, band), py in exposure.items():
            rows.append({"row": row["row"], "sex": sex, "age_band": band,
                         "rate": round(hit.get((sex, band), 0) / py, 6)})
    return pd.DataFrame(rows)


def morbidity_table(out: Path, year: int = 2025, window: int = WINDOW) -> pd.DataFrame:
    """New episodes per person-year: report (per Omani, for the age and sex mix of the cohort)
    and simulated.  One line per group of fitted rows, then the rows a disease module owns."""
    from ..build.morbidity import load_spec, report_rates
    spec, report = load_spec(), report_rates()
    routing = pd.read_csv(Path(__file__).resolve().parents[2] / "config" / "care_routing" / "conditions.csv",
                          dtype=str, keep_default_na=False)
    cond, exposure = _episodes(Path(out), range(year - window + 1, year + 1))
    total = float(exposure.sum())
    expected = lambda row: sum(report.get((row, sex, band), 0.0) * py for (sex, band), py in exposure.items())
    groups: dict[str, dict] = {}
    for row in spec["rows"]:
        g = groups.setdefault(row["group"], {"codes": set(), "expected": 0.0})
        g["codes"] |= set(row["existing"]) | {c["code"] for c in row["concepts"]}
        g["expected"] += expected(row["row"])
    groups["Injuries"] = {"codes": set(routing[routing["category"] == "injury"]["code"]),
                          "expected": expected("Injuries")}
    rows = [{"comparison": "new outpatient episodes per person per year", "item": name,
             "report_per_omani": g["expected"] / total,
             "simulated": float(cond["CODE"].isin(g["codes"]).sum()) / total, "fitted": "yes"}
            for name, g in groups.items()]
    for item in spec.get("not_added", []):
        hit = cond["DESCRIPTION"].str.contains(item["pattern"], case=False, regex=True)
        rows.append({"comparison": "new outpatient episodes per person per year, disease modules",
                     "item": item["row"], "report_per_omani": expected(item["row"]) / total,
                     "simulated": float(hit.sum()) / total, "fitted": item.get("fitted", "no")})
    df = pd.DataFrame(rows)
    df["ratio"] = (df["simulated"] / df["report_per_omani"]).round(2)
    return df.round(4)


def write_report(out: Path, reference_date: str) -> dict:
    """validation/utilisation.csv: rates per person against the report."""
    out = Path(out)
    year = care_delivery.report_year(reference_date)
    use = table(measure(out, year))
    df = pd.concat([use, morbidity_table(out, year)])[COLUMNS]
    folder = out / "validation"
    folder.mkdir(parents=True, exist_ok=True)
    df.to_csv(folder / "utilisation.csv", index=False)
    row = use.set_index("item")
    return {"clinic_visits_per_person": float(row.loc["clinic visits, all", "simulated"]),
            "report_visits_per_omani": float(row.loc["clinic visits, all", "report_per_omani"]),
            "births_per_1000": float(row.loc["births per 1,000 people", "simulated"]),
            "report": str(folder / "utilisation.csv")}


def pool(root: Path, partitions: list[dict]) -> dict:
    """Average the per-partition rates of a batch run, weighted by patients."""
    frames = []
    for part in partitions:
        df = pd.read_csv(root / part["folder"] / "validation" / "utilisation.csv")
        frames.append(df.assign(weight=part["living"]))
    df = pd.concat(frames)
    df["simulated"] = df["simulated"] * df["weight"]
    out = df.groupby(["comparison", "item"], as_index=False, sort=False).agg(
        report_per_omani=("report_per_omani", "first"), simulated=("simulated", "sum"),
        fitted=("fitted", "first"), weight=("weight", "sum"))
    out["simulated"] = out["simulated"] / out["weight"]
    # A ratio of two pooled rates, not the mean of the partitions' ratios.
    item = out["item"]
    sessions = float(out.loc[item == "haemodialysis sessions", "simulated"].iloc[0])
    patients = float(out.loc[item == "patients on haemodialysis per 100,000", "simulated"].iloc[0]) / 1e5
    out.loc[item == "haemodialysis sessions per patient per month", "simulated"] = \
        sessions / patients / 12 if patients else 0.0
    out["simulated"] = out["simulated"].round(4)
    out["ratio"] = (out["simulated"] / out["report_per_omani"]).round(2)
    (root / "validation").mkdir(exist_ok=True)
    out[COLUMNS].to_csv(root / "validation" / "utilisation.csv", index=False)
    row = out.set_index("item")
    return {"clinic_visits_per_person": float(row.loc["clinic visits, all", "simulated"]),
            "births_per_1000": float(row.loc["births per 1,000 people", "simulated"]),
            "report": str(root / "validation" / "utilisation.csv")}
