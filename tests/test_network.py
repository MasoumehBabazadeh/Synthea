"""The care network is rebuilt from the MOH Annual Health Report 2025 on every run."""
import csv
from collections import Counter

import pytest
import yaml

from omansynth.build.network import REPORT, build_network, roster, summarize
from omansynth.paths import CONFIG, DATA_REF


@pytest.fixture(scope="module")
def network():
    return build_network()


def test_institutions_match_report(network):
    levels = Counter(f["level"] for f in network["facilities"])
    # Tables 3-3 to 3-13: 54 hospitals, 25 extended health centres, 194 health centres.
    assert levels["health_centre"] == 194 and levels["extended_health_centre"] == 25
    assert sum(n for k, n in levels.items() if "hospital" in k) == 54
    assert levels["national_hospital"] == 4 and levels["local_hospital"] == 33
    names = [f["name"] for f in network["facilities"]]
    assert len(names) == len(set(names)) == 273
    # "As Suwaiq" has visits in Table 7-18 but no institution in Chapter 3.
    assert network["unmatched_report_names"] == ["As Suwaiq"]


def test_patients_can_reach_the_network(network):
    with open(DATA_REF / "wilayats.csv", newline="", encoding="utf8") as f:
        wilayats = list(csv.DictReader(f))
    governorates = {f["governorate"] for f in network["facilities"]}
    assert governorates == {w["governorate"] for w in wilayats}
    for governorate in governorates:
        local = [f for f in network["facilities"] if f["governorate"] == governorate]
        for clinic in ("gp", "emergency", "general_medicine", "obgyn", "dental"):
            assert any(clinic in f["services"] for f in local), (governorate, clinic)
    assert all("gp" in f["services"] or "hospital" in f["level"] for f in network["facilities"])


def test_every_clinic_is_staffed(network):
    for f in network["facilities"]:
        for sid, clinic in f["services"].items():
            owner = clinic.get("staff_of")
            assert sid in network["services"]
            if owner:
                assert f["services"][owner]["posts"] and not f["services"][owner].get("staff_of")
            else:
                assert sum(clinic["posts"].values()) >= 1, (f["name"], sid)


def test_specialists_follow_table_4_13(network):
    """Posts placed for a specialty stay close to the consultants and specialists reported."""
    reported = Counter()
    with open(REPORT / "workforce/t4-13_moh_consultants_specialists_by_specialty_and_unit.csv",
              newline="", encoding="utf8") as f:
        for r in csv.DictReader(f):
            if r["unit"] not in ("Total", "National HQ", "Medical Services") and r["total"]:
                reported[r["specialty"]] += float(r["total"])
    posts = summarize(network)["clinician_posts"]
    # one-to-one specialties; the excess is the one post kept at clinics the report lists
    # without a resident specialist
    for row, specialty in (("Ophthalmology", "OPHTHALMOLOGY"), ("Dermatology", "DERMATOLOGY"),
                           ("Orthopedic Surgery", "ORTHOPEDIC SURGERY"), ("Psychiatry", "PSYCHIATRY"),
                           ("Obstetrics & Gynecology", "OBSTETRICS/GYNECOLOGY"),
                           ("Emergency Medicine", "EMERGENCY MEDICINE"), ("Radiology", "DIAGNOSTIC RADIOLOGY")):
        assert reported[row] * 0.95 <= posts[specialty] <= reported[row] * 1.15 + 5, (row, posts[specialty])
    staff = roster(network)
    assert staff["nurses"] == pytest.approx(3916 + 506 + 811, abs=60)
    assert staff["dietitians"] == 235


def test_posts_scale_with_the_cohort():
    small, full = roster(build_network(100_000)), roster(build_network())
    assert small["gp"] < full["gp"] and small["specialists"] < full["specialists"]
    clinics = sum(1 for f in build_network(1)["facilities"] for s in f["services"].values()
                  if not s.get("staff_of"))
    assert sum(v for k, v in roster(build_network(1)).items() if k != "sites") == clinics


def test_routing_tables(network):
    services = set(network["services"])
    routing = network["routing"]
    assert len(routing["conditions"]) > 350 and len(routing["procedures"]) > 400
    for row in routing["conditions"].values():
        assert row["service"] in services | {"none"}
        assert row["management"] in network["rules"]["phc_share"]
    assert routing["conditions"]["44054006"]["service"] == "diabetes_endocrine"
    assert routing["conditions"]["44054006"]["chronic"] and not routing["conditions"]["444814009"]["chronic"]
    assert routing["encounters"]["wellness|410620009"] == "child_health"
    assert routing["conditions"]["714628002"]["management"] == "always"      # prediabetes: primary care
    pathways = yaml.safe_load((CONFIG / "care_pathways.json").read_text())["pathways"]
    assert all(v["clinic"] in services for p in pathways for v in p["visits"])


def test_report_totals_are_reproduced(network):
    """Routing weights add up to the national clinic totals of Table 7-9 (within assumptions)."""
    total = Counter()
    for f in network["facilities"]:
        for sid, clinic in f["services"].items():
            total[sid] += clinic["weight"]
    assert total["emergency"] == pytest.approx(1_046_577, rel=0.08)
    assert total["gp"] == pytest.approx(9_544_389, rel=0.06)
    assert total["birth_spacing"] == pytest.approx(105_067, rel=0.06)   # headings of 7-19/7-20 exchanged
    assert total["dental"] == pytest.approx(544_787, rel=0.12)
    assert total["plastic_surgery"] > 25_000 and total["hand_surgery"] > 15_000


def test_referral_centres_receive_outpatients(network):
    by = {f["name"]: f for f in network["facilities"]}
    for hospital, clinic in (("Khawlah Hospital", "neurosurgery"), ("Royal Hospital", "haematology"),
                             ("An Nahdah Hospital", "maxillofacial"), ("Royal Hospital", "cardiothoracic_surgery"),
                             ("Khawlah Hospital", "hand_surgery"), ("Saham Hospital", "emergency")):
        assert by[hospital]["services"][clinic]["weight"] > 0, (hospital, clinic)
    # A psychiatric hospital is not a general A&E.
    assert by["Al Masarra Hospital"]["services"]["emergency"]["weight"] < 1000
    assert all(c["basis"] for f in network["facilities"] for c in f["services"].values())
    dialysis = [f["name"] for f in network["facilities"] if "dialysis" in f["services"]]
    assert len(dialysis) == 32 and "Al Khaburah Extended Health Center" in dialysis


# Hospital clinic of Tables 7-17 and 7-18 -> the clinic of the care network that holds its visits.
HOSPITAL_CLINICS = {
    "General medicine": "general_medicine", "Cardiology": "cardiology",
    "Gastroenterology": "gastroenterology", "Nephrology": "nephrology",
    "Dermatology": "dermatology", "Neurology": "neurology", "Psychiatry": "psychiatry",
    "Oncology": "oncology", "Orthopaedics": "orthopaedics", "Ophthalmology": "ophthalmology",
    "Gynaecology and obstetrics": "obgyn", "Paediatrics and child health": "paediatrics",
    "Dental": "dental"}

# Diagnoses whose pathway is headed by one specialty (care_pathways.json "lead_specialty") while
# the visits the disease modules create go to another clinic (care_routing/conditions.csv).
LEAD_AND_CLINIC_DIFFER = {
    "91857003": "haematology", "91861009": "haematology", "109989006": "haematology",   # leukaemia, myeloma
    "399326009": "urology",                                                              # bladder cancer
    "64859006": "general_medicine",                                                      # osteoporosis
    "408856003": "psychiatry", "192127007": "psychiatry",                                # autism, ADHD
    "128188000": "neurology"}                                                            # cerebral palsy


def test_hospital_clinic_visits_match_the_network(network):
    """Two transcriptions of Tables 7-17 and 7-18 agree for every hospital the pathway file names.

    The network also holds hospitals the file leaves out (Al Mazyunah, Muscat Taafi Center)."""
    import json
    cells = json.loads((CONFIG / "care_pathways.json").read_text())["clinic_visits_2025"]
    facilities = {f["name"]: f for f in network["facilities"]}
    assert set(cells) == set(HOSPITAL_CLINICS)
    checked = 0
    for clinic, hospitals in cells.items():
        for name, visits in hospitals.items():
            if name == "As Suwayq Hospital":      # in Table 7-18, without an institution in Chapter 3
                assert name not in facilities
                continue
            got = facilities[name]["services"][HOSPITAL_CLINICS[clinic]]
            assert got["basis"] == "visits" and round(got["visits"]) == visits, (clinic, name)
            checked += 1
    assert checked == 134
    # The other direction: no printed cell of a named hospital is missing from the file.
    named = {name for hospitals in cells.values() for name in hospitals} - {"As Suwayq Hospital"}
    for clinic, service in HOSPITAL_CLINICS.items():
        for name in named:
            got = facilities[name]["services"].get(service)
            if got and got["basis"] == "visits":
                assert name in cells[clinic], (clinic, name)
    # Table 7-18, dental clinics: Al Mazyunah 2,759, Samail 6,120, Sinaw 8,148, Bahla none.
    assert cells["Dental"]["Samail Hospital"] == 6120 and cells["Dental"]["Sinaw Hospital"] == 8148
    assert "Bahla Hospital" not in cells["Dental"]
    assert round(facilities["Al Mazyunah Hospital"]["services"]["dental"]["visits"]) == 2759


def test_lead_specialties_and_routing_agree(network):
    """The lead specialty of a diagnosis and the clinic the network routes it to belong to the
    same row of the report's clinic tables, except for the pinned diagnoses."""
    import json
    scenario = json.loads((CONFIG / "care_pathways.json").read_text())
    row, services = scenario["specialty_clinics"], network["services"]
    leads = {code: path["lead_specialty"] for path in scenario["pathways"] for code in path["codes"]}
    leads.update({code: lead for lead, codes in scenario["encounter_specialties"].items()
                  for code in codes})
    offered = {s["specialty"] for s in services.values()}
    different, same_row = {}, {}
    for code, lead in leads.items():
        assert lead in offered and lead in row
        service = network["routing"]["conditions"][code]["service"]
        clinic = services[service]
        # Antenatal, birth spacing and dental care are primary care clinics in the network.
        if clinic["level"] != "phc" and row.get(clinic["specialty"]) != row[lead]:
            different[code] = service
        elif clinic["level"] != "phc" and clinic["specialty"] != lead:
            same_row[code] = service
    assert different == LEAD_AND_CLINIC_DIFFER
    # Same row of the report, another specialty: the report counts chest medicine and haematology
    # outpatients with general medicine, and the network sends these two there.
    assert same_row == {"233604007": "general_medicine", "87522002": "general_medicine"}   # pneumonia, iron deficiency
    for path in scenario["pathways"]:
        for visit in path["visits"] + ([path["adult_visit"]] if path.get("adult_visit") else []):
            if visit["site"] == "HOSPITAL" and visit["specialty"] != "CLINICAL NURSE SPECIALIST":
                assert services[visit["clinic"]]["specialty"] == visit["specialty"], visit["role"]
