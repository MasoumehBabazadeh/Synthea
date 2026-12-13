"""Build the Oman *resource overlay* for Synthea.

Synthea loads geography, names, providers, payers, immunisation schedule and
biometric constants from its classpath.  We place a directory containing
Oman-specific versions of those resources *before* the Synthea jar on the
classpath, so every lookup resolves to the Oman file without modifying the
upstream jar.

Files written (relative to the overlay root):
  geography/demographics.csv   one row per wilayat, Omani/expat age-sex mix
  geography/zipcodes.csv       wilayat centroids + postal codes
  geography/timezones.csv      Oman -> Gulf Standard Time
  geography/fipscodes.csv      minimal rows (used only by CMS exporters)
  geography/sdoh.csv           governorate-level social determinants
  geography/foreign_birthplace.json
  names.yml                    Omani given / family names
  providers/*.csv              MOH hospitals, health centres, polyclinics
  payers/*.csv                 MOH (citizens) + mandatory private insurance
  immunization_schedule.json   Oman national EPI schedule
  biometrics.yml               adult weight-gain dynamics (calibrated BMI)
"""
from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

import yaml

from ..paths import DATA_DERIVED, DATA_REF, EPI
from ..data_prep.population import GROUPS_5Y, write_population_csv
from .engine import read_stock_resource

STATE = "Oman"
STATE_ABBR = "OM"


# --------------------------------------------------------------------------- #
# Demographics
# --------------------------------------------------------------------------- #
def _read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _age_sex_profile(scope: str) -> tuple[list[float], float, float]:
    """Return (age distribution over 18 Synthea groups, male share, n people)."""
    omani_path = DATA_DERIVED / "population_omani_2025_by_age_sex.csv"
    if not omani_path.exists():
        write_population_csv(omani_path)
    om = _read_csv(omani_path)
    om_counts = [int(r["male"]) + int(r["female"]) for r in om]
    om_male = sum(int(r["male"]) for r in om)
    om_total = sum(om_counts)

    pop = yaml.safe_load(open(EPI / "demographics.yaml"))["population_2025"]
    ex = _read_csv(DATA_REF / "population_non_omani_2025_estimate.csv")
    ex_total = pop["non_omani_total"]
    ex_counts = [float(r["share_of_non_omani"]) * ex_total for r in ex]
    ex_male = sum(float(r["share_of_non_omani"]) * float(r["male_share"]) * ex_total for r in ex)

    if scope == "omani":
        counts, male, total = om_counts, om_male, om_total
    elif scope == "non_omani":
        counts, male, total = ex_counts, ex_male, ex_total
    elif scope == "total":
        counts = [a + b for a, b in zip(om_counts, ex_counts)]
        male, total = om_male + ex_male, om_total + ex_total
    else:
        raise ValueError(f"unknown scope {scope!r}")
    s = sum(counts)
    return [c / s for c in counts], male / total, total


def _race_mix(scope: str, cfg: dict) -> dict:
    """Synthea race categories used as a *nationality carrier*.

    Synthea's demographics loader overwrites the OTHER column, so a pure
    "other" population cannot be produced.  Omani nationals are therefore
    carried by WHITE (all Oman-specific module branches key on it, and the
    pooled-cohort CVD equations use their non-Black coefficients); expatriates
    by ASIAN (South Asia/Philippines), BLACK (East Africa) and NATIVE (Arab
    and other expatriates).  Labels are rewritten to nationality in the CSV
    post-processing step.
    """
    om_share = cfg["population_2025"]["omani_total"] / (
        cfg["population_2025"]["omani_total"] + cfg["population_2025"]["non_omani_total"])
    expat = cfg["expatriate_origin_mix"]
    races = {"WHITE": 0.0, "BLACK": 0.0, "ASIAN": 0.0, "NATIVE": 0.0, "OTHER": 0.0}
    if scope == "omani":
        races["WHITE"] = 1.0
    else:
        w_ex = 1.0 if scope == "non_omani" else 1 - om_share
        for k, v in expat.items():
            races[k.upper()] += w_ex * v
        if scope == "total":
            races["WHITE"] += om_share
    return races


def write_demographics(root: Path, scope: str) -> None:
    cfg = yaml.safe_load(open(EPI / "demographics.yaml"))
    ages, male_share, total = _age_sex_profile(scope)
    races = _race_mix(scope, cfg)
    wil = _read_csv(DATA_REF / "wilayats.csv")
    gov_pop = {r["governorate"]: float(r["share"]) for r in cfg["governorate_share_omani"]}
    gw = {}
    for r in wil:
        gw[r["governorate"]] = gw.get(r["governorate"], 0.0) + float(r["weight_in_governorate"])
    income = cfg["household_income_usd_thousands"]
    edu = cfg["education_adults"]

    header = (["ID", "COUNTY", "NAME", "STNAME", "POPESTIMATE2015", "CTYNAME", "TOT_POP",
               "TOT_MALE", "TOT_FEMALE", "WHITE", "HISPANIC", "BLACK", "ASIAN", "NATIVE", "OTHER"]
              + [str(i) for i in range(1, 19)] + list(income.keys())
              + ["LESS_THAN_HS", "HS_DEGREE", "SOME_COLLEGE", "BS_DEGREE"])
    out = root / "geography" / "demographics.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        for i, r in enumerate(wil, start=1):
            share = gov_pop[r["governorate"]] * float(r["weight_in_governorate"]) / gw[r["governorate"]]
            n = max(1, int(round(share * total)))
            w.writerow([f"OM{i:03d}", f"{i:03d}", r["wilayat"], STATE, n, r["governorate"], n,
                        round(male_share, 6), round(1 - male_share, 6),
                        races["WHITE"], 0.0, races["BLACK"], races["ASIAN"], races["NATIVE"],
                        races["OTHER"]]
                       + [round(a, 6) for a in ages] + list(income.values())
                       + [edu["less_than_hs"], edu["hs_degree"], edu["some_college"],
                          edu["bs_degree"]])


def write_geography(root: Path) -> None:
    geo = root / "geography"
    geo.mkdir(parents=True, exist_ok=True)
    wil = _read_csv(DATA_REF / "wilayats.csv")
    with open(geo / "zipcodes.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["", "USPS", "ST", "NAME", "ZCTA5", "LAT", "LON"])
        for r in wil:
            w.writerow(["", STATE, STATE_ABBR, r["wilayat"], r["postal_code"], r["lat"], r["lon"]])
    with open(geo / "timezones.csv", "w", newline="") as f:
        csv.writer(f).writerows([["STATE", "ST", "TIMEZONE", "TZ"],
                                 [STATE, STATE_ABBR, "Gulf Standard Time", "GST"]])
    with open(geo / "fipscodes.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["zip", "city", "state", "latitude", "longitude", "fipscounty", "county",
                    "ssacounty", "fipsstate"])
        for i, r in enumerate(wil, start=1):
            w.writerow([r["postal_code"], r["wilayat"], STATE_ABBR, r["lat"], r["lon"],
                        f"99{i:03d}", r["governorate"].upper(), f"99{i:03d}", "99.0"])
    config = yaml.safe_load((EPI / "demographics.yaml").read_text())
    default = config["social_determinants"]
    overrides = config.get("social_by_governorate", {})
    govs = sorted({r["governorate"] for r in wil})
    if set(overrides) - set(govs):
        raise ValueError("Unknown SDOH governorate")
    with open(geo / "sdoh.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["FIPS_CODE", "COUNTY_CODE", "COUNTY", "ST", "STATE", "FOOD_INSECURITY",
                    "SEVERE_HOUSING_COST_BURDEN", "UNEMPLOYED", "NO_VEHICLE_ACCESS", "UNINSURED"])
        for i, g in enumerate(govs, start=1):
            sd = {**default, **overrides.get(g, {})}
            if sd.keys() != default.keys() or not all(0 <= x <= 1 for x in sd.values()):
                raise ValueError(f"Invalid social determinant for {g}")
            w.writerow([f"99{i:03d}", f"{i:03d}", g, STATE_ABBR, STATE.upper(),
                        sd["food_insecurity"], sd["severe_housing_cost_burden"],
                        sd["unemployed"], sd["no_vehicle_access"], sd["uninsured"]])
    with open(geo / "foreign_birthplace.json", "w") as f:
        json.dump(yaml.safe_load(open(EPI / "demographics.yaml"))["foreign_birthplaces"], f, indent=2)


def write_names(root: Path) -> None:
    ref = yaml.safe_load(open(DATA_REF / "omani_names.yml"))
    lists = {"M": ref["male"], "F": ref["female"], "family": ref["family"]}
    names = {"english": lists, "spanish": lists, "street": ref["street"]}
    with open(root / "names.yml", "w") as f:
        yaml.safe_dump(names, f, allow_unicode=True, width=200)


# --------------------------------------------------------------------------- #
# Providers & payers
# --------------------------------------------------------------------------- #
PROVIDER_HEADER = ["provider_num", "npi", "name", "address", "city", "state", "zip",
                   "fips_county", "lat", "lon", "phone", "provider_type_code", "category",
                   "emergency", "upin", "pin", "region_code", "bed_count", "clia_lab_number"]


def write_providers(root: Path) -> None:
    prov = root / "providers"
    prov.mkdir(parents=True, exist_ok=True)
    wil = {r["wilayat"]: r for r in _read_csv(DATA_REF / "wilayats.csv")}
    hosp = _read_csv(DATA_REF / "moh_hospitals.csv")

    def row(num, name, w, lat, lon, ptype, emergency, beds=""):
        return [num, f"9{num:09d}", name, f"{w['wilayat']}, {w['governorate']}", w["wilayat"],
                STATE_ABBR, w["postal_code"], "", lat, lon, "+968 2400 0000", ptype, "",
                str(emergency).lower(), "", "", "", beds, ""]

    with open(prov / "hospitals.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(PROVIDER_HEADER)
        for i, h in enumerate(hosp, start=1):
            w.writerow(row(100000 + i, h["name"], wil[h["wilayat"]], h["lat"], h["lon"],
                           "00-09", True, h["beds"]))
    # one health centre per wilayat (+ an extra one in large wilayats) = primary care
    pc_rows, uc_rows = [], []
    k = 0
    for name, w_ in wil.items():
        n_centres = 1 + int(float(w_["weight_in_governorate"]) >= 0.25)
        for j in range(n_centres):
            k += 1
            lat = float(w_["lat"]) + 0.01 * j
            lon = float(w_["lon"]) + 0.01 * j
            suffix = "" if j == 0 else f" {j + 1}"
            pc_rows.append(row(200000 + k, f"{name} Health Centre{suffix}", w_, lat, lon,
                               "00-04", False))
        if float(w_["weight_in_governorate"]) >= 0.15:
            uc_rows.append(row(300000 + k, f"{name} Extended Health Centre (Polyclinic)", w_,
                               float(w_["lat"]) - 0.01, float(w_["lon"]) - 0.01, "12-70", True))
    for fname, rows in (("primary_care_facilities.csv", pc_rows),
                        ("urgent_care_facilities.csv", uc_rows)):
        with open(prov / fname, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(PROVIDER_HEADER)
            w.writerows(rows)
    # Specialised long-term services are delivered by MOH hospitals in Oman;
    # reuse tertiary hospitals for dialysis / rehab / hospice / home health.
    tertiary = [h for h in hosp if h["level"] == "tertiary"]
    for fname, offset in (("dialysis.csv", 400000), ("rehab.csv", 500000),
                          ("hospice.csv", 600000), ("home_health_agencies.csv", 700000),
                          ("nursing.csv", 800000), ("longterm.csv", 900000)):
        with open(prov / fname, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(PROVIDER_HEADER)
            for i, h in enumerate(tertiary, start=1):
                label = fname.replace(".csv", "").replace("_", " ").title()
                w.writerow(row(offset + i, f"{h['name']} - {label} Unit", wil[h["wilayat"]],
                               h["lat"], h["lon"], "00-09", False))
    # US-only facility types -> empty files
    for fname in ("va_facilities.csv", "ihs_facilities.csv", "ihs_centers.csv",
                  "primary_care_facilities_children.csv", "primary_care_facilities_women.csv",
                  "ambulatory_surgical_center.csv"):
        with open(prov / fname, "w", newline="") as f:
            csv.writer(f).writerow(PROVIDER_HEADER)


def write_payers(root: Path) -> None:
    """Oman: MOH provides free care to citizens; employers must insure expats
    (Dhamani mandatory health insurance, phased in from 2024)."""
    pay = root / "payers"
    pay.mkdir(parents=True, exist_ok=True)
    companies = [
        ["Id", "Name", "Address", "City", "State Headquarterd", "Zip", "Phone",
         "States Covered", "Ownership"],
        ["10000", "Ministry of Health Oman", "Ministry Street", "Muscat", STATE_ABBR, "113",
         "+968 2435 7777", "*", "Government"],
        ["20000", "MOH Social Welfare Coverage", "Ministry Street", "Muscat", STATE_ABBR, "113",
         "+968 2435 7777", "*", "Government"],
        ["30000", "MOH Dual Coverage", "Ministry Street", "Muscat", STATE_ABBR, "113",
         "+968 2435 7777", "*", "Government"],
        ["40000", "Dhamani Mandatory Health Insurance", "Al Khuwair", "Muscat", STATE_ABBR,
         "133", "+968 2400 0000", "*", "Private"],
    ]
    plans_h = ["Payer Id", "Plan Id", "Name", "Services Covered", "Deductible",
               "Default Coinsurance", "Default Copay", "Monthly Premium", "Max Out of Pocket",
               "Medicare Supplement", "Is ACA Plan", "Income Based Premium",
               "Eligibility Policy", "Start Year", "End Year", "Priority Level", "Notes"]
    plans = [plans_h,
             ["10000", "10001", "MOH Citizen Healthcare (free at point of care)", "*", "0", "0",
              "0", "0", "0", "false", "false", "false", "GENERIC", "0", "", "1",
              "Omani citizens receive free MOH care"],
             ["40000", "40001", "Dhamani Basic Plan", "*", "0", "0.2", "1", "25", "1000",
              "false", "false", "false", "GENERIC", "2024", "", "2", "Expatriate cover"]]
    for name, rows in (("insurance_companies.csv", companies), ("insurance_plans.csv", plans)):
        with open(pay / name, "w", newline="") as f:
            csv.writer(f).writerows(rows)
    # Minimal eligibility table: no US poverty / Medicaid income files needed.
    elig = [["Name", "Poverty Multiplier", "Income Threshold", "Age Threshold",
             "Qualifying Codes", "Qualifying Attributes", "Poverty Multiplier File",
             "Spenddown File", "Acceptance Likelihood", "Sub-Eligibilities",
             "Logical Operator", "Notes"],
            ["MedicareEligible", "", "", "65", "", "end_stage_renal_disease = true", "", "",
             "", "", "or", "unused in Oman (no plan references it)"],
            ["MedicaidEligible", "", "", "", "", "blindness = true", "", "", "", "", "or",
             "unused in Oman"],
            ["DualEligible", "", "", "", "", "", "", "", "0.85",
             "MedicareEligible|MedicaidEligible", "and", "unused in Oman"]]
    with open(pay / "insurance_eligibilities.csv", "w", newline="") as f:
        csv.writer(f).writerows(elig)


# --------------------------------------------------------------------------- #
# Immunisations & biometrics
# --------------------------------------------------------------------------- #
def write_immunizations(root: Path) -> None:
    sched = yaml.safe_load(open(EPI / "immunizations.yaml"))["schedule"]
    out = {}
    for key, v in sched.items():
        out[key] = {"code": {"system": "http://hl7.org/fhir/sid/cvx", "code": str(v["cvx"]),
                             "display": v["display"]},
                    "at_months": v["at_months"], "first_available": v["first_available"]}
        if v.get("remark"):
            out[key]["remark"] = v["remark"]
    with open(root / "immunization_schedule.json", "w") as f:
        json.dump(out, f, indent=2)


def write_biometrics(root: Path) -> None:
    stock = yaml.safe_load(read_stock_resource("biometrics.yml"))
    bmi = yaml.safe_load(open(EPI / "anthropometry.yaml"))["synthea_lifecycle"]
    stock["lifecycle"].update(bmi)
    # Use the stage 5 interval already used by the metabolic kidney module.
    stock["metabolic"]["basic_panel"]["creatinine_clearance"]["esrd"] = [5, 14]
    with open(root / "biometrics.yml", "w") as f:
        yaml.safe_dump(stock, f, sort_keys=False)


def build_overlay(root: Path, scope: str) -> Path:
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    write_demographics(root, scope)
    write_geography(root)
    write_names(root)
    write_providers(root)
    write_payers(root)
    write_immunizations(root)
    write_biometrics(root)
    return root
