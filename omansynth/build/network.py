"""Build the MOH care network: facilities, clinics, beds, clinician posts and routing.

Everything here is derived from the MOH Annual Health Report 2025 tables in
``data/raw/moh_annual_report_2025`` plus the service catalogue and stated
assumptions in ``config/care_delivery.yaml``.  The result is one JSON document
read by the Java care module (``om.synthea.care.Network``):

* ``facilities``  the 273 MOH institutions of Tables 3-3..3-13 with level, opening
  year, coordinates and, per service, the outpatient weight (visits in 2025),
  inpatient beds and clinician posts;
* ``services``    clinic catalogue (label, clinician specialty, fallbacks);
* ``routing``     condition / encounter / procedure code -> service.

Report figures are used as printed, with one exception that is stated in the
``assumptions`` (the swapped column headings of Tables 7-19 and 7-20).  Where the report is
silent - visits of single health centres, the casualty share of "GP / A & E" rows, clinics
known only from beds or specialists - the rule used is written next to the code and listed
in ``assumptions``; each clinic carries the ``basis`` of its routing weight.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
from collections import defaultdict
from pathlib import Path

import yaml

from ..paths import CONFIG, DATA_RAW, DATA_REF

REPORT = DATA_RAW / "moh_annual_report_2025"
ROUTING = CONFIG / "care_routing"

# Wilayat spellings printed in Tables 3-3..3-13 -> data/reference/wilayats.csv.
WILAYAT = {
    "AL Jabal Alakhdar": "Nizwa",  # wilayat created in 2022; centroid file predates it
    "Al Buraymi": "Al Buraimi", "Al Jazir": "Al Jazer", "Al Kamil Wa Al Wafi": "Al Kamil Wal Wafi",
    "Al Mazuynah": "Al Mazyunah", "Al Rustaq": "Ar Rustaq", "Dalkut": "Dhalkut", "Dank": "Dhank",
    "Dima wa at Taiyin": "Dima Wa At Taiyyin", "Hayma": "Haima",
    "Jaalan bani bu Ali": "Jaalan Bani Bu Ali", "Jaalan bani bu Hasan": "Jaalan Bani Bu Hassan",
    "Madaha": "Madha", "Muhut": "Mahout", "Mutrah": "Muttrah",
    "Shalim wa juzor al Hallniyat": "Shalim and the Hallaniyat Islands", "Thumrayt": "Thumrait",
    "Wadi bani Khalid": "Wadi Bani Khalid",
}
# Governorate spellings used by the simulation (data/reference/wilayats.csv).
GOVERNORATE = {"Al Buraymi": "Al Buraimi"}
# Unit names of the workforce tables -> governorate names of the facility tables.
UNIT = {
    "North Al Batinah": "Al Batinah North", "South Al Batinah": "Al Batinah South",
    "North Ash Sharqiyah": "Ash Sharqiyah North", "South Ash Sharqiyah": "Ash Sharqiyah South",
    "Muscat Governorate (excl. national hospitals)": "Muscat",
    "Sultan Qaboos (Salalah)": "As Sultan Qaboos Hospital",
    "Al Nahdah Hospital": "An Nahdah Hospital",
    "Jaalan Bani Bu Ali (JBB Ali)": "Jaalan Bani Bu Ali Hospital",
}
NATIONAL = ["Royal Hospital", "Khawlah Hospital", "An Nahdah Hospital", "Al Masarra Hospital"]
# Clinic-table names -> institution names of Tables 3-3..3-13.
ALIAS = {
    "as sultan qaboos h": "As Sultan Qaboos Hospital", "muscat taafi": "Muscat Taafi Center",
    "khowlah": "Khawlah Hospital", "tawi atayr": "Tawi Atayr Hospital",
    "wadi dama wa taiyin": "Wadi Dama Wa At Taiyin Hospital",
    "seeb": "As Seeb Extended Health Center", "hay as salam": "Hai As Salam Extended Health Center",
    "quriyat": "Qurayyat Extended Health Center", "buraymi": "Al Buraymi Extended Health Center",
    "khaburah": "Al Khaburah Extended Health Center",
    "murtfaat al amirat": "Murtafa'at Al Amirat Extended Health Center",
}
# Table 3-22 dialysis unit descriptions -> institution (D where the unit is a
# stand-alone centre: it is attached to the named institution of the same wilayat).
DIALYSIS = {
    "Renal Dialysis Centre, Bowshar": "Bawshar Extended Health Center",
    "Renal Dialysis Unit, Royal Hospital": "Royal Hospital",
    "Renal Dialysis Unit, Quriyaat Hospital": "Qurayyat Hospital",
    "Renal Dialysis Centre, Seeb": "As Seeb Extended Health Center",
    "Renal Dialysis Centre, Al Amrat": "Murtafa'at Al Amirat Extended Health Center",
    "Renal Dialysis Unit, Sultan Qaboos Hospital": "As Sultan Qaboos Hospital",
    "Renal Dialysis Unit, Taqah Hospital": "Taqah Hospital",
    "Renal Dialysis Unit, ALMazyoona Hospital": "Al Mazyunah Hospital",
    "Renal Dialysis Unit, Khasab Hospital": "Khasab Hospital",
    "Renal Dialysis Unit, Dibba Hospital": "Daba Hospital",
    "Renal Dialysis Unit, Al Buraymi Hospital": "Al Buraymi Hospital",
    "Renal Dialysis Unit, Nizwa Hospital": "Nizwa Hospital",
    "Renal Dialysis Unit, Samail Hospital": "Samail Hospital",
    "Renal Dialysis Unit, Bahla EHC": "Bahla Extended Health Center",
    "Renal Dialysis Unit, Sohar Hospital": "Sohar Hospital",
    "Renal Dialysis Unit, Sohar EHC": "Sohar Extended Health Center",
    "Renal Dialysis Unit, Shinas EHC": "Shinas Extended Health Center",
    "Renal Dialysis Unit, Suwaiq EHC": "As Suwayq Extended Health Center",
    "Renal Dialysis Unit, Saham EHC": "Saham Extended Health Center",
    "Renal Dialysis Unit, Rustaq Hospital": "Ar Rustaq Hospital",
    "Renal Dialysis Unit, Musannah EHC": "Al Musanaah Extended Health Center",
    "Renal Dialysis Unit, Sur Hospital": "Sur Hospital",
    "Renal Dialysis Unit, Jaalan Bani Bu Ali EHC": "Jaalan Bani Bu Ali Extended Health Center",
    "Renal Dialysis Unit, Masirah": "Masirah Hospital",
    "Renal Dialysis Unit, Ibra Hospital": "Ibra Hospital",
    "Renal Dialysis Unit, Sinaw Hospital": "Sinaw Hospital",
    "Renal Dialysis Unit, Ibri Hospital": "Ibri Hospital",
    "Renal Dialysis Unit, Yankul Hospital": "Yanqul Hospital",
    "Renal Dialysis Unit, Haima Hospital": "Hayma Hospital",
    "Renal Dialysis Unit, Al Jazer Hospital": "Al Jazir Hospital",
    "Renal Dialysis Unit, Mahawt Health Center": "Mahawt Health Center",
}
LEVEL = {
    "national_referral_governorate_hospital": "national_hospital",
    "governorate_hospital": "governorate_hospital",
    "governorate_hospital_addiction_centre": "governorate_hospital",
    "wilayat_hospital": "wilayat_hospital", "local_hospital": "local_hospital",
    "extended_health_centre": "extended_health_centre",
    "health_centre_with_beds": "health_centre", "health_centre_without_beds": "health_centre",
}
PHC_LEVELS = {"health_centre", "extended_health_centre", "local_hospital"}
HOSPITAL_LEVELS = {"national_hospital", "governorate_hospital", "wilayat_hospital"}


def _rows(rel: str) -> list[dict]:
    with open(REPORT / rel, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _num(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _key(name: str) -> str:
    """Institution name without its type words, for matching across tables."""
    s = name.lower().replace("’", "'")
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"\b(extended health cent(er|re)|health cent(er|re)|hospital|ehc|center|h\.)(?=\s|$)",
               " ", s)
    return re.sub(r"[^a-z']+", " ", s).strip()


def _clean(name: str, kind: str) -> str:
    """Printed institution name with one spelling of its type."""
    base = re.sub(r"\s*\((with beds|local hospital)\)", "", name, flags=re.I).strip()
    base = re.sub(r"\bhealth cent(er|re)\b", "Health Center", base, flags=re.I)
    base = re.sub(r"\bEHC\b", "Extended Health Center", base)
    if kind == "local_hospital" and "hospital" not in base.lower():
        base += " Hospital"
    return re.sub(r"\s+", " ", base)


def _jitter(name: str) -> tuple[float, float]:
    """Stable offset of at most about 3 km so facilities of a wilayat do not coincide."""
    h = hashlib.sha256(name.encode()).digest()
    return ((h[0] / 255) - 0.5) * 0.06, ((h[1] / 255) - 0.5) * 0.06


def _apportion(total: float, weights: dict) -> dict:
    """Largest-remainder split of an integer total across weighted keys."""
    total = int(round(total))
    live = {k: w for k, w in weights.items() if w > 0}
    if total <= 0 or not live:
        return {}
    s = sum(live.values())
    exact = {k: total * w / s for k, w in live.items()}
    out = {k: int(math.floor(v)) for k, v in exact.items()}
    rest = total - sum(out.values())
    for k in sorted(exact, key=lambda k: (out[k] - exact[k], str(k)))[:rest]:
        out[k] += 1
    return {k: v for k, v in out.items() if v}


def load_facilities() -> list[dict]:
    """Institutions of Tables 3-3..3-13 with coordinates from the wilayat centroid."""
    wil = {r["wilayat"]: r for r in csv.DictReader(open(DATA_REF / "wilayats.csv", encoding="utf-8"))}
    # Keep surveyed coordinates for hospitals already in the reference file.
    known = {_key(r["name"]): r for r in csv.DictReader(open(DATA_REF / "moh_hospitals.csv", encoding="utf-8"))}
    old = {"khoula": "khawlah", "al nahdha": "an nahdah", "sultan qaboos": "as sultan qaboos",
           "haima": "hayma", "al buraimi": "al buraymi", "thumrait": "thumrayt",
           "jaalan bani bu hassan": "jaalan bani bu hasan", "dibba": "daba", "duqm": "ad duqm"}
    known = {old.get(k, k): v for k, v in known.items()}
    seen, out = set(), []
    for r in _rows("facilities/institutions_tables_3-3_to_3-13.csv"):
        level = LEVEL[r["type"]]
        name = _clean(r["institution"], r["type"])
        gov = GOVERNORATE.get(r["governorate"], r["governorate"])
        if name in seen:                       # two governorates use the same centre name
            name = f"{name} ({gov})"
        seen.add(name)
        w = wil[WILAYAT.get(r["wilayat_as_printed"], r["wilayat_as_printed"])]
        ref = known.get(_key(name)) if "hospital" in level else None
        dx, dy = _jitter(name)
        lat, lon = float(w["lat"]) + dx, float(w["lon"]) + dy
        if ref:
            # A surveyed position is kept unless it lies outside the wilayat the report names.
            away = math.hypot((float(ref["lon"]) - float(w["lon"])) * math.cos(math.radians(lat)),
                              float(ref["lat"]) - float(w["lat"])) * 111.0
            if away <= 10.0:
                lat, lon = float(ref["lat"]), float(ref["lon"])
        year = re.search(r"\d{4}", r["year_opening"])
        out.append({
            # "governorate" is the spelling patients carry (data/reference/wilayats.csv);
            # "report_governorate" the one printed in the report tables.
            "name": name, "level": level, "type": r["type"], "governorate": w["governorate"],
            "report_governorate": gov,
            "wilayat": w["wilayat"], "wilayat_as_printed": r["wilayat_as_printed"],
            "postal_code": w["postal_code"], "lat": round(lat, 5), "lon": round(lon, 5),
            "beds": int(_num(r["beds"])), "opened": int(year.group()) if year else None,
            "maternity": r["maternity_beds_D"] == "1", "radiology": r["radiology_R"] == "1",
            "laboratory": r["laboratory_L"] == "1", "report_table": r["table_no"],
            "services": {}})
    return out


class Network:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.services = cfg["services"]
        self.facilities = load_facilities()
        self.by_name = {f["name"]: f for f in self.facilities}
        self.by_key = defaultdict(list)
        for f in self.facilities:
            self.by_key[(_key(f["name"]), f["level"] in PHC_LEVELS and f["level"] != "local_hospital")].append(f)
        self.unmatched: list[str] = []
        self.unplaced: list[dict] = []
        self.assumptions: list[str] = []
        self.posts_reported: dict = defaultdict(float)

    # ---- lookup ---------------------------------------------------------
    def find(self, printed: str, ehc: bool = False) -> dict | None:
        key = _key(printed)
        if key in ALIAS:
            return self.by_name.get(ALIAS[key])
        if ehc:
            hits = [f for f in self.by_key.get((key, True), []) if f["level"] == "extended_health_centre"]
        else:
            hits = [f for f in self.by_key.get((key, False), [])]
        if len(hits) == 1:
            return hits[0]
        self.unmatched.append(printed)
        return None

    def svc(self, facility: dict, service: str) -> dict:
        return facility["services"].setdefault(
            service, {"weight": 0.0, "visits": 0.0, "basis": "", "beds": 0, "posts": {}})

    def clinic_services(self, label: str, level: str, swapped: bool = False) -> list[str]:
        """Services evidenced by one printed clinic row."""
        text = label.lower() + " "
        if swapped:
            # Tables 7-19 and 7-20: the "Birth Spacing" and "Natal Care" headings are exchanged.
            return ["antenatal"] if "birth spacing" in text else ["birth_spacing"] if "natal" in text \
                else self.clinic_services(label, level)
        out = []
        for sid, s in self.services.items():
            if not any(re.search(r"(?<![a-z])" + re.escape(k), text) for k in s.get("opd", [])):
                continue
            if s.get("hospital_levels_only") and level in ("health_centre", "local_hospital"):
                continue
            out.append(sid)
        if "general surgery" in text or text.startswith("surgery clinics"):
            out = [s for s in out if s == "general_surgery"]
        if "general practice" in text or text.startswith("gp /"):
            out = [s for s in out if s in ("gp", "emergency")]
            if level == "local_hospital":         # its general practitioners also cover casualty
                out = ["gp", "emergency"]
        return out

    def casualty_share(self) -> float:
        """Share of a "GP / A & E" row that is casualty outside the governorate hospitals.

        Table 7-9 prints 1,046,577 A&E visits nationally; the "GP / A & E" rows of the
        governorate and national hospitals (Table 7-17) account for most of them.  The rest
        is spread over the same rows of wilayat hospitals, local hospitals and extended
        health centres, which are otherwise general practice.
        """
        national = sum(_num(r["visits"]) for r in _rows(
            "opd-utilisation/t7-09_opd_visits_by_clinic_type_governorate.csv")
            if r["governorate"] == "National Total" and r["clinic_type"].startswith("Accident"))
        main = other = 0.0
        for rel, col, clinic in self.TABLES:
            for r in _rows(rel):
                label = r[clinic].lower()
                if r["measure"] != "visits" or r[col].lower().startswith("all ") or not (
                        label.startswith("gp /") or "general practice" in label):
                    continue
                if "t7-17" in rel:
                    main += _num(r["value"])
                else:
                    other += _num(r["value"])
        return min(1.0, max(0.0, (national - main) / other)) if other else 0.0

    TABLES = [("opd-utilisation/t7-17_governorate_hospital_opd_visits_by_specialty.csv", "hospital", "specialty"),
              ("opd-utilisation/t7-18_wilayat_hospital_opd_visits_by_specialty.csv", "hospital", "specialty"),
              ("opd-utilisation/t7-16_extended_health_centre_visits_by_specialty.csv", "extended_health_centre", "specialty"),
              ("opd-utilisation/t7-19_local_hospital_opd_visits_by_specialty.csv", "hospital", "clinic_type")]

    # ---- clinics (Tables 7-16..7-20) --------------------------------------
    def credit(self, facility: dict, label: str, value: float, swapped: bool, share: float,
               basis: str = "visits") -> None:
        sids = self.clinic_services(label, facility["level"], swapped)
        main = facility["level"] in ("national_hospital", "governorate_hospital")
        for sid in sids:
            part = value
            if set(sids) == {"gp", "emergency"}:
                # One printed row for general practice and casualty.
                if main:
                    if sid == "gp":
                        continue              # the hospital's row is its A&E department
                else:
                    part = value * (share if sid == "emergency" else 1.0 - share)
            s = self.svc(facility, sid)
            s["weight"] += part
            s["visits"] += value
            s["basis"] = basis
            if len(sids) > 1 and not (main and set(sids) == {"gp", "emergency"}):
                s["shared_row"] = True

    def add_clinics(self) -> None:
        share = self.casualty_share()
        for rel, col, clinic in self.TABLES:
            for r in _rows(rel):
                if r["measure"] != "visits" or r[col].lower().startswith("all ") or _num(r["value"]) <= 0:
                    continue
                if r[clinic].lower().startswith("total"):
                    continue
                f = self.find(r[col], "t7-16" in rel)
                if f is not None:
                    self.credit(f, r[clinic], _num(r["value"]), "t7-19" in rel, share)
        self.assumptions.append(
            f"'GP / A & E' rows outside governorate and national hospitals: {share:.1%} is taken as "
            "casualty and the rest as general practice, so that casualty visits add up to the "
            "national A&E total of Table 7-9.")
        self.assumptions.append(
            "Tables 7-19 and 7-20: the 'Birth Spacing' and 'Natal Care' column headings are read "
            "as exchanged. As printed they give 4.4 times the national birth-spacing visits of "
            "Table 7-9; exchanged they agree within 3%. The local-hospital column then also "
            "contains gynaecology.")
        # Health centres: only governorate totals are printed (Table 7-20); every
        # centre of a governorate gets the governorate mean per clinic type.
        centres = defaultdict(list)
        for f in self.facilities:
            if f["level"] == "health_centre":
                centres[f["report_governorate"]].append(f)
        for r in _rows("opd-utilisation/t7-20_health_centre_opd_visits_by_clinic_type_governorate.csv"):
            gov = GOVERNORATE.get(r["governorate"], r["governorate"])
            if r["measure"] != "visits" or gov not in centres or r["clinic_type"].lower().startswith("total"):
                continue
            for f in centres[gov]:
                self.credit(f, r["clinic_type"], _num(r["value"]) / len(centres[gov]), True, 0.0,
                            "governorate mean")
        self.assumptions.append("Health centres: Table 7-20 prints visits by governorate only; each "
                                "centre is given its governorate's mean per clinic type.")
        # Extended health centres and local hospitals without a row still run primary care.
        for level, table in (("extended_health_centre", "7-16"), ("local_hospital", "7-19")):
            group = [f for f in self.facilities if f["level"] == level]
            have = [f for f in group if f["services"]]
            for f in group:
                if f["services"]:
                    continue
                for sid in ("gp", "emergency", "child_health", "antenatal", "birth_spacing", "dental"):
                    vals = sorted(h["services"].get(sid, {}).get("weight", 0) for h in have)
                    if vals[len(vals) // 2] > 0:
                        s = self.svc(f, sid)
                        s["weight"], s["basis"] = vals[len(vals) // 2], "median of its level"
                if "obs & gyn" in f["name"].lower():
                    s = self.svc(f, "obgyn")
                    s["weight"], s["basis"] = f["services"]["antenatal"]["weight"], "median of its level"
                self.assumptions.append(f"{f['name']}: no row in Table {table}; given primary care "
                                        "clinics at the median volume of its level.")

    # ---- beds (Tables 3-15..3-17) -----------------------------------------
    def add_beds(self) -> None:
        owner = {}
        for sid, s in self.services.items():
            for label in s.get("beds", []):
                owner[label] = sid
        for r in _rows("facilities/hospital_beds_by_specialty_all_hospitals.csv"):
            beds = int(_num(r["beds"]))
            sid = owner.get(f"{r['specialty_group']}/{r['specialty']}")
            if beds <= 0 or sid is None:
                continue
            f = self.find(r["hospital"])
            if f is not None:
                self.svc(f, sid)["beds"] += beds

    def add_dialysis(self) -> None:
        seen = set()
        for r in _rows("facilities/table_3-22_other_health_facilities.csv"):
            if r["facility_type"] != "renal_dialysis":
                continue
            printed = r["description_as_printed"]
            # The English column prints "Saham EHC" twice; the Arabic cell of the second row
            # reads Al Khaburah EHC (facilities/NOTES.md).
            name = "Al Khaburah Extended Health Center" if printed in seen and "Saham" in printed \
                else DIALYSIS.get(printed, "")
            seen.add(printed)
            f = self.by_name.get(name)
            if f is None:
                self.unmatched.append(printed)
                continue
            s = self.svc(f, "dialysis")
            s["weight"] += max(1.0, _num(r["no_of_beds"]))
            s["basis"] = "dialysis stations"
            year = re.search(r"\d{4}", r["year_opening"] or "")
            if year:
                s["opened"] = min(int(year.group()), s.get("opened", 9999))

    def add_assumed_sites(self) -> None:
        default = float(self.cfg["staffing"]["assumed_clinic_visits"])
        for sid, s in self.services.items():
            printed = sorted(f["services"][sid]["weight"] for f in self.facilities
                             if f["services"].get(sid, {}).get("basis") == "visits")
            for name in s.get("sites", []):
                c = self.svc(self.by_name[name], sid)
                if c["weight"] <= 0:
                    # Size of a typical clinic of this kind, or a nominal one if none is printed.
                    c["weight"] = printed[len(printed) // 2] if printed else default
                    c["basis"] = "assumed site"
        # A general hospital without an A&E row still receives emergencies.
        for level in ("governorate_hospital", "wilayat_hospital"):
            group = [f for f in self.facilities if f["level"] == level]
            vals = sorted(f["services"]["emergency"]["weight"] for f in group
                          if f["services"].get("emergency", {}).get("weight", 0) > 0)
            for f in group:
                if "general_medicine" in f["services"] and "emergency" not in f["services"]:
                    c = self.svc(f, "emergency")
                    c["weight"], c["basis"] = vals[len(vals) // 2], "median of its level"
                    self.assumptions.append(f"{f['name']}: no A&E row in the report; given the "
                                            "median A&E volume of its level.")

    def follow(self) -> None:
        """Clinics that exist wherever another clinic does (primary care nursing)."""
        for sid, s in self.services.items():
            if s.get("follows"):
                for f in self.facilities:
                    if s["follows"] in f["services"]:
                        c = self.svc(f, sid)
                        c["weight"], c["basis"] = f["services"][s["follows"]]["weight"], "follows " + s["follows"]

    # ---- workforce (Tables 4-8, 4-10..4-13) --------------------------------
    def unit_facilities(self, unit: str) -> list[dict]:
        unit = UNIT.get(unit, unit)
        if unit in self.by_name:
            return [self.by_name[unit]]
        gov = GOVERNORATE.get(unit, unit)
        return [f for f in self.facilities
                if f["report_governorate"] == gov and f["name"] not in NATIONAL]

    def main_hospital(self, unit: str) -> dict | None:
        fs = [f for f in self.unit_facilities(unit) if f["level"] in ("national_hospital", "governorate_hospital")]
        return max(fs, key=lambda f: f["beds"]) if fs else None

    def post(self, facility: dict, service: str, specialty: str, n: int) -> None:
        if n > 0:
            posts = self.svc(facility, service)["posts"]
            posts[specialty] = posts.get(specialty, 0) + n

    def add_specialists(self) -> None:
        by_row = defaultdict(list)
        for sid, s in self.services.items():
            if s.get("workforce"):
                by_row[s["workforce"]].append(sid)
        skip = set(self.cfg["staffing"]["excluded_units"]) | {"Total"}
        per_post = float(self.cfg["staffing"]["visits_per_specialist"])
        per_bed = float(self.cfg["staffing"]["visits_per_bed"])
        for r in _rows("workforce/t4-13_moh_consultants_specialists_by_specialty_and_unit.csv"):
            n, sids = _num(r["total"]), by_row.get(r["specialty"], [])
            if n <= 0 or r["unit"] in skip or r["specialty"] in ("Grand Total",):
                continue
            fs = self.unit_facilities(r["unit"])
            # Specialists in a unit that prints no clinic or beds for them: the clinic is at
            # the unit's main hospital.
            if sids and self.services[sids[0]]["level"] == "specialist" \
                    and not any(sid in f["services"] for f in fs for sid in sids):
                hosp = self.main_hospital(r["unit"])
                if hosp is not None:
                    c = self.svc(hosp, sids[0])
                    c["weight"], c["basis"] = per_post * n, "specialists"
            weights = {}
            for f in fs:
                for sid in sids:
                    s = f["services"].get(sid)
                    if s is None or (sid == "gp" and f["level"] not in PHC_LEVELS):
                        continue
                    weights[(f["name"], sid)] = s["weight"] + per_bed * s["beds"]
            placed = _apportion(n, weights)
            if not placed:
                self.unplaced.append({"specialty": r["specialty"], "unit": r["unit"], "posts": int(n),
                                      "why": "no clinic of this kind in the unit" if sids
                                      else "not a patient-facing clinic in the catalogue"})
            for (name, sid), k in placed.items():
                spec = self.services[sid].get("workforce_specialty", self.services[sid]["specialty"])
                self.post(self.by_name[name], sid, spec, k)
                self.posts_reported[r["specialty"]] += k
        # Clinics known only from beds or specialists still see outpatients.
        for f in self.facilities:
            for sid, s in f["services"].items():
                if s["weight"] <= 0 and self.services[sid]["level"] == "specialist":
                    doctors = sum(s["posts"].values())
                    if s["beds"] > 0:
                        s["weight"], s["basis"] = per_bed * s["beds"], "beds"
                    elif doctors:
                        s["weight"], s["basis"] = per_post * doctors, "specialists"
        self.assumptions.append(
            "Table 4-13 gives specialists by specialty and unit, not by clinic: posts are split "
            "across the unit's clinics in proportion to their 2025 visits plus "
            f"{per_bed:.0f} visits per inpatient bed.")
        self.assumptions.append(
            f"Clinics the report shows only through beds or specialists are given {per_bed:.0f} "
            f"outpatient visits per bed, or {per_post:.0f} per specialist, as routing weight.")

    def add_general_practitioners(self) -> None:
        """Medical officers: hospital GPs staff A&E, the rest the primary care clinics."""
        gp_unit, hosp_gp = {}, {}
        skip = set(self.cfg["staffing"]["excluded_units"]) | {"Total MOH"}
        for r in _rows("workforce/t4-10_moh_manpower_by_governorate_and_national_hospital.csv"):
            if r["category_code"] == "2.3" and r["unit"] not in skip:
                gp_unit[r["unit"]] = _num(r["total"])
        for r in _rows("workforce/t4-11_t4-12_moh_manpower_by_hospital.csv"):
            if r["measure"] != "number":
                continue
            name = UNIT.get(r["hospital"], r["hospital"])
            f = self.by_name.get(name) or self.find(name)
            if f is None:
                continue
            if r["category"].startswith("General Practitioners"):
                hosp_gp[f["name"]] = _num(r["value"])
            elif r["category"] == "Doctors" and r["table_no"] == "4-12" and f["name"] not in hosp_gp:
                # Where Table 4-12 gives doctors without the general-practitioner line.
                specialists = sum(sum(s["posts"].values()) for s in f["services"].values())
                hosp_gp[f["name"]] = max(1.0, _num(r["value"]) - specialists)
        for unit, total in gp_unit.items():
            fs = self.unit_facilities(unit)
            if len(fs) == 1:                       # a national hospital reported as its own unit
                self.post(fs[0], "emergency" if "emergency" in fs[0]["services"] else "general_medicine",
                          "GENERAL PRACTICE", int(total))
                continue
            used = 0.0
            for f in fs:
                if f["name"] in hosp_gp:
                    self.post(f, "emergency", "GENERAL PRACTICE", int(hosp_gp[f["name"]]))
                    used += hosp_gp[f["name"]]
            weights = {f["name"]: f["services"]["gp"]["weight"] for f in fs
                       if "gp" in f["services"] and f["name"] not in hosp_gp}
            for name, k in _apportion(max(0.0, total - used), weights).items():
                self.post(self.by_name[name], "gp", "GENERAL PRACTICE", k)

    def add_cadres(self) -> None:
        st = self.cfg["staffing"]
        gp_sites = {f["name"]: f["services"]["gp"]["weight"] for f in self.facilities
                    if "gp" in f["services"] and f["level"] in PHC_LEVELS}
        for name, k in _apportion(st["phc_nurses"], gp_sites).items():
            self.post(self.by_name[name], "phc_nurse", "CLINICAL NURSE SPECIALIST", k)
        volume = {f["name"]: sum(s["weight"] for k, s in f["services"].items()
                                 if k not in ("phc_nurse", "dialysis"))
                  for f in self.facilities if f["level"] != "health_centre"}
        for sid, key in (("hospital_nurse", "outpatient_nurses"), ("dietitian", "dietitians")):
            sites = {n: v for n, v in volume.items() if self.by_name[n]["level"] != "local_hospital"}
            for name, k in _apportion(st[key], sites).items():
                c = self.svc(self.by_name[name], sid)
                c["weight"], c["basis"] = volume[name], "institution volume"
                self.post(self.by_name[name], sid, self.services[sid]["specialty"], k)
        units = {f["name"]: f["services"]["dialysis"]["weight"] for f in self.facilities
                 if "dialysis" in f["services"]}
        for name, k in _apportion(st["renal_nurses"], units).items():
            self.post(self.by_name[name], "dialysis", "CLINICAL NURSE SPECIALIST", k)
        # Dentists and physiotherapists by unit (Table 4-10).
        skip = set(st["excluded_units"]) | {"Total MOH"}
        for r in _rows("workforce/t4-10_moh_manpower_by_governorate_and_national_hospital.csv"):
            if r["unit"] in skip or r["category_code"] not in ("3.0", "3", "7.0", "7"):
                continue
            fs, dental = self.unit_facilities(r["unit"]), r["category_code"].startswith("3")
            if dental:
                weights = {f["name"]: f["services"]["dental"]["weight"] for f in fs if "dental" in f["services"]}
                sid = "dental"
            else:
                weights = {f["name"]: volume[f["name"]] for f in fs if f["name"] in volume}
                sid = "physiotherapy"
            for name, k in _apportion(_num(r["total"]), weights).items():
                if sid == "physiotherapy":
                    c = self.svc(self.by_name[name], sid)
                    c["weight"], c["basis"] = volume[name], "institution volume"
                self.post(self.by_name[name], sid, self.services[sid]["specialty"], k)

    def finish(self, scale: float) -> None:
        """Share GP posts with the GP-run clinics, guarantee one post per clinic, scale."""
        for f in self.facilities:
            hospital_owner = {"child_health": "paediatrics", "antenatal": "obgyn", "birth_spacing": "obgyn"}
            for sid, s in f["services"].items():
                share = self.services[sid].get("shares_staff_with")
                if share:
                    # In hospitals these clinics are run by the owning department, in
                    # primary care by the general practitioners.
                    owner = hospital_owner.get(sid)
                    if share not in f["services"] or (f["level"] in HOSPITAL_LEVELS and owner in f["services"]):
                        share = owner if owner in f["services"] else "emergency"
                    if share in f["services"]:
                        s["staff_of"] = share
                        s["posts"] = {}
                elif sid == "emergency" and not s["posts"] and "gp" in f["services"]:
                    s["staff_of"] = "gp"          # no emergency physicians on site: GPs cover casualty
            for sid, s in f["services"].items():
                if s.get("staff_of"):
                    continue
                if not s["posts"]:
                    s["posts"] = {self.services[sid]["specialty"]: 1}
                    s["minimum_post"] = True
                s["reported_posts"] = dict(s["posts"])
                # Scale the clinic, keep at least one post, then keep the mix of professions.
                total = max(1, int(round(sum(s["posts"].values()) * scale)))
                s["posts"] = _apportion(total, s["posts"])
            for s in f["services"].values():
                s["weight"], s["visits"] = round(s["weight"], 1), round(s["visits"], 1)


def load_routing() -> dict:
    """Code -> service tables reviewed for the Omani system (config/care_routing)."""
    out = {"conditions": {}, "encounters": {}, "procedures": {}}
    with open(ROUTING / "conditions.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out["conditions"][r["code"]] = {
                "service": r["service"], "management": r["phc_management"],
                "chronic": r["chronic"].strip().lower() == "true", "category": r["category"],
                "display": r["display"]}
    with open(ROUTING / "encounters.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["service"].strip():
                out["encounters"][f"{r['class']}|{r['code']}"] = r["service"].strip()
    with open(ROUTING / "procedures.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out["procedures"][r["code"]] = {"service": r["service"], "setting": r["setting"]}
    return out


def referral_factors(factors: dict | None = None, prefix: str = "referral_") -> dict:
    """Fitted values of config/calibration/factors.yaml per clinic, e.g. ``pathway_<clinic>``: the
    share of patients with a pathway condition the clinic follows (report Tables 7-16 to 7-19)."""
    if factors is None:
        from .modules import load_factors
        factors = load_factors()
    return {k[len(prefix):]: float(v) for k, v in sorted(factors.items()) if k.startswith(prefix)}


def build_network(staffing_population: int | None = None, factors: dict | None = None) -> dict:
    cfg = yaml.safe_load(open(CONFIG / "care_delivery.yaml", encoding="utf-8"))
    net = Network(cfg)
    net.add_clinics()
    net.add_beds()
    net.add_dialysis()
    net.add_assumed_sites()
    net.follow()
    net.add_specialists()
    net.add_general_practitioners()
    net.add_cadres()
    reference = cfg["staffing"]["reference_population"]
    scale = min(1.0, (staffing_population or reference) / reference)
    net.finish(scale)
    routing = load_routing()
    # "@specialist" (encounters only): a visit after referral, routed to the clinic of its reason.
    known = set(net.services) | {"none", "@specialist"}
    bad = sorted({v["service"] for v in routing["conditions"].values()} |
                 set(routing["encounters"].values()) |
                 {v["service"] for v in routing["procedures"].values()} - known - {""})
    bad = [b for b in bad if b not in known]
    if bad:
        raise ValueError(f"config/care_routing uses services missing from care_delivery.yaml: {bad}")
    services = {}
    for sid, s in net.services.items():
        services[sid] = {"label": s["label"], "level": s["level"], "specialty": s["specialty"],
                         "fallback": s.get("fallback", [])}
    return {
        "source": cfg["source"], "staffing_scale": round(scale, 6),
        "staffing_population": staffing_population or reference,
        "tenure_years": cfg["staffing"]["tenure_years"],
        "earliest_year": cfg["staffing"]["earliest_year"],
        "rules": dict(cfg["routing"], pathway_share=referral_factors(factors, "pathway_")),
        "titles": cfg["titles"], "services": services,
        "facilities": net.facilities, "routing": routing,
        "assumptions": net.assumptions, "unmatched_report_names": sorted(set(net.unmatched)),
        "unplaced_posts": net.unplaced,
    }


def summarize(network: dict) -> dict:
    """Counts used by the documentation, tests and the run summary."""
    levels, posts, sites = defaultdict(int), defaultdict(int), defaultdict(int)
    for f in network["facilities"]:
        levels[f["level"]] += 1
        for sid, s in f["services"].items():
            sites[sid] += 1
            for spec, n in s.get("posts", {}).items():
                posts[spec] += n
    return {"facilities": dict(levels), "clinician_posts": dict(sorted(posts.items())),
            "sites_per_service": dict(sorted(sites.items())),
            "staffing_scale": network["staffing_scale"]}


def roster(network: dict) -> dict:
    """Posts by the groups the run summary and dashboard use (same rule as the Java module)."""
    group = {"GENERAL PRACTICE": "gp", "FAMILY PRACTICE": "gp", "CLINICAL NURSE SPECIALIST": "nurses",
             "REGISTERED DIETITIAN OR NUTRITION PROFESSIONAL": "dietitians", "DENTIST": "dentists",
             "PHYSICAL THERAPY": "therapists"}
    out = dict.fromkeys(["gp", "specialists", "nurses", "dietitians", "dentists", "therapists"], 0)
    for spec, n in summarize(network)["clinician_posts"].items():
        out[group.get(spec, "specialists")] += n
    out["sites"] = len(network["facilities"])
    return out


def write_network(path: Path, staffing_population: int | None = None,
                  factors: dict | None = None) -> dict:
    network = build_network(staffing_population, factors)
    path.write_text(json.dumps(network, ensure_ascii=False, indent=1), encoding="utf-8")
    return network
