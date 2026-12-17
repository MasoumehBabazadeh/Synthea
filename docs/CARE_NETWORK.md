# The MOH care network: who sees which patient, and where

Every encounter in the output is attributed to a Ministry of Health institution, a clinic of
that institution and a clinician of the specialty that runs the clinic. Conditions,
medications, procedures and observations inherit this through their `ENCOUNTER` key.
The network is rebuilt on every run from the **MOH Annual Health Report 2025** (National
Centre for Health Information; `data/raw/Annual_Report.pdf`, tables extracted to
`data/raw/moh_annual_report_2025/`).

Evidence tiers used below: **A** printed in the report, **D** an assumption of this project
(the report is silent). Every D item is listed under [Assumptions](#assumptions).

## Inputs

| File | Content | Tier |
|---|---|---|
| `data/raw/moh_annual_report_2025/facilities/` | 273 institutions with governorate, wilayat, type, beds and opening year (Tables 3-3 to 3-13); beds by specialty (3-15 to 3-17); 32 dialysis units (3-22) | A |
| `data/raw/moh_annual_report_2025/opd-utilisation/` | 2025 outpatient visits by clinic and institution (Tables 7-9, 7-16 to 7-20) | A |
| `data/raw/moh_annual_report_2025/workforce/` | consultants and specialists by specialty and unit (4-13), staff by governorate and hospital (4-10 to 4-12) | A |
| `config/care_delivery.yaml` | clinic catalogue: which report rows evidence each clinic, routing rules, staffing constants | A + D |
| `config/care_routing/conditions.csv` | 374 condition and reason codes: owning clinic, how much is managed in primary care, long-term or not | D |
| `config/care_routing/encounters.csv` | encounter types that name their clinic (well-child visit, prenatal visit ...) | D |
| `config/care_routing/procedures.csv` | 436 procedure codes: clinic and setting | D |

The three routing tables are clinical judgement about MOH practice. They were written for the
codes this simulator can emit and have **not** been reviewed by an Omani clinician. They are
plain CSV so that a reviewer can correct a row without touching code.

## What is built (`omansynth/build/network.py`)

* **Institutions.** 54 hospitals (4 national referral hospitals, 11 governorate-level
  including Muscat Taafi Center, 6 wilayat, 33 local), 25 extended health centres, 194
  health centres. Names are the report's. Coordinates are **not** in the report: each
  institution sits at its wilayat centroid with a fixed offset of up to about 3 km, except
  hospitals already surveyed in `data/reference/moh_hospitals.csv`.
* **Clinics.** A clinic exists at an institution if the report prints visits for it there
  (7-16 to 7-19), beds for its specialty (3-15 to 3-17), a dialysis unit (3-22) or
  specialists of that kind in the unit (4-13). Each clinic has a routing weight and the
  `basis` of that weight: printed 2025 visits where the report gives them; otherwise 150
  visits per bed, 1,500 per specialist, the governorate mean (health centres) or an
  assumed value. Summed over the country the weights reproduce Table 7-9 for general
  practice, A&E, birth spacing and dental clinics within 3 to 12% (`tests/test_network.py`).
* **Clinician posts.** Consultants and specialists of Table 4-13 are placed in the clinics
  of their unit in proportion to visits. General practitioners (Table 4-10) staff the
  primary care clinics, after the general practitioners of governorate hospitals (4-11)
  are placed in accident and emergency. Dentists and physiotherapists follow Table 4-10;
  3,916 primary care nurses, 506 outpatient nurses, 811 renal nurses and 235 dietitians
  follow Table 4-8. At full scale this gives 13,079 posts (3,834 GPs and family
  physicians, 2,969 other physicians, 5,239 nurses, 397 dentists, 405 physiotherapists,
  235 dietitians). Ward nurses, pharmacists and laboratory staff are not simulated.
  287 specialists of Table 4-13 are not placed and are listed under `unplaced_posts` in
  `care_network.json`: laboratory specialties, 167 "General Practice" specialists (131 of
  them in one governorate, an inconsistency of the table) and 8 family physicians at the
  Royal Hospital. 188 clinics that the report shows without a specialist keep one post.
* **Scaling.** Posts are multiplied by `cohort / 3,039,349` (Omani population) and every
  clinic keeps at least one. A 1,000,000-patient cohort has about 4,600 posts; cohorts
  below about 100,000 have one post per clinic. For batches the scale uses the whole
  cohort, so every partition sees the same directory.

`care_network.json` in each output folder is the exact network the run used;
`csv/facility_clinics.csv` is the same information as a table. Its
`REPORTED_VISITS_2025` column is filled only where the report prints visits for that
institution and clinic; `REPORTED_ROW_SHARED` marks printed rows that cover two clinics
("GP / A & E", "Child Health, Immunization & Paediatric"). `ROUTING_WEIGHT` and
`WEIGHT_BASIS` are the model's, not the report's.

## How an encounter is routed (`om.synthea.care.Network`)

Routing happens once per patient, after the life has been simulated, so the whole chart is
known. All choices are hashes of stable identifiers: routing never draws from the patient's
random stream and cannot change the simulated disease course.

1. **Clinic.** First match of: a haemodialysis or radiotherapy procedure in the visit; the
   encounter type; the reason code; the first diagnosis recorded in the visit; the first
   procedure; the default of the encounter class.
2. **Level.**
   * Emergency class: an accident and emergency department of the patient's governorate,
     chosen in proportion to its reported visits and falling with distance.
     Obstetric and neonatal emergencies go straight to the owning department.
   * Admissions: the owning specialty at a hospital that has beds for it.
   * Other visits: primary care clinics (general practice, child health, antenatal, birth
     spacing, dental) are held at a centre of the patient's wilayat or at a hospital of
     the governorate that runs that clinic. For
     conditions shared with primary care, a fixed share of visits is seen by the GP
     (`phc_share`: always 1.0, mostly 0.8, shared 0.5, specialist 0.0); the rest go to the
     specialist clinic.
   * Referred problems (`referral` in `conditions.csv`: everyday diagnoses that have a
     specialist clinic, such as back pain or hearing loss) are always first seen in general
     practice. Only the new-patient and follow-up visits of a referral
     (`@specialist` in `encounters.csv`) go to the clinic that owns the diagnosis; the rule
     recorded is `referral`. [Use of services](UTILISATION.md) describes how many are referred.
   * Under-13s go to paediatrics or paediatric surgery instead of the adult medical and
     general surgical clinics. Visits booked by a care pathway follow the same rule (a child
     with sickle cell disease is booked with the paediatric clinic, and the visit carries the
     paediatrician's title).
   * Each care pathway names the specialty that heads it (`lead_specialty` in
     `config/care_pathways.json`) and has a scheduled hospital visit with that specialist;
     one pathway moves that assessment to adult services at 18 (`adult_visit`). The lead
     table and `conditions.csv` name the same report clinic for all but eight diagnoses (and the
     same specialty for all but ten), which
     `tests/test_network.py` pins; see [care teams](CARE_TEAMS.md#clinical-responsibility-and-hospital-selection).
   * Clinics for women or for children are never given to other patients: an adult is seen
     by the adult service, and a shared laboratory code never sends a man to antenatal care.
3. **Institution.** Choice is in proportion to the clinic's weight (beds for admissions)
   and falls with distance (half as likely at 30 km; 10 km for emergencies). Primary care
   never leaves the governorate. Specialist care uses a clinic of the patient's governorate. If the governorate has none, problems that need
   the subspecialty are referred to the nearest clinic in the country, and shared-care
   problems are seen by the general clinic of the home governorate (for example asthma by
   internal medicine). Institutions are not used before their opening year.
4. **Clinician.** A post of that clinic. Patients keep the same clinician in a clinic;
   accident and emergency and wards assign by visit. Each post changes hands every 10 years
   on its own calendar, so nobody has a 60-year career.

`csv/encounter_services.csv` records the result for every encounter: clinic, level
(`primary`, `specialist`, `emergency`, `inpatient`), institution level and the rule that
decided (`reason`, `reason+primary_care`, `reason+referred_out`, `procedure` ...).

## Care teams

`care_teams.csv` has one row per episode of a long-term condition (`chronic` in
`conditions.csv`) or of a condition with a care pathway. Its members
(`care_team_members.csv`) are the clinicians who saw the patient for that condition: the
diagnosing clinician, pathway roles (diabetes nurse, dietitian ...) and every clinician of a
general practice or specialist clinic whose visit has the condition as its reason or as the
reason of a prescription or procedure. `ENCOUNTERS`, `START` and `LAST_SEEN` say how often
and when. A member not seen for the condition in the last two years of the episode has
left: `STOP` is then the last visit, and `care_teams.CURRENT_MEMBERS` counts the others.
An open condition with no visit in two years has no current member, which is what the
record says. A pathway visit that a substitute clinic had to take is labelled with the
clinician's real role (a child's "neurologist" visit is with a paediatrician).
Self-limiting conditions (sinusitis, sprains) have no care team; their clinician is on the
encounter.

## Checked against the report

`validation/care_delivery.csv` compares the reference year with the report as shares. In a
10,000-patient batch on seeds not used for fitting (`-p 10000 -s 7 --batch-size 2000`),
after utilisation was fitted ([Use of services](UTILISATION.md)):

| Comparison | Mismatch (half the summed absolute difference) | Before fitting |
|---|---|---|
| Visits by clinic type, Table 7-9 | 1.5 points | 27.2 |
| Specialist clinics by specialty, Tables 7-16 to 7-19 | 8.5 points | 58.5 |
| Hospitals vs centres, Table 7-1 | 1.8 points | 2.3 |

Outpatient clinic visits per person were 5.07 (report: 5.1 per Omani). The remaining
specialist difference is oncology (2.6% simulated vs 0.6%), psychiatry (2.3% vs 4.2%),
cardiology (0.6% vs 2.5% in this batch: the clinic depends on a few patients with heart
failure, with 52 visits here, 310 per 10,000 people in the fitting cohorts and 174
reported), plastic and hand surgery (almost no visits), and
clinics with visits in the cohort but no printed outpatient figure (haematology, chest
medicine, rheumatology). Gynaecology clinics reach 52% of their reported visits.

The network sends each generated encounter to the right clinic; how many encounters of each
kind exist is set by the disease modules and the fitted factors of
[Use of services](UTILISATION.md).

## Assumptions

All tier D. Change them in `config/care_delivery.yaml` or the routing tables.

* The share of visits handled in primary care for each management class (`phc_share`).
* Tables 7-19 and 7-20: the "Birth Spacing" and "Natal Care" headings are read as
  exchanged. As printed they give 4.4 times the national birth-spacing visits of Table 7-9;
  exchanged they agree within 3%. The files in `data/raw` keep the printed headings.
* "GP / A & E" rows outside governorate and national hospitals: 6.3% is casualty and the
  rest general practice, so that casualty adds up to the A&E total of Table 7-9.
* Distance decay of clinic choice (`travel_km: 30`, `emergency_km: 10`).
* Routing weight of clinics without printed visits: 150 visits per bed, 1,500 per
  specialist, 5,000 for an assumed site of a clinic type the report never counts.
* A care-team member is current if seen in the last two years (`team_active_years`).
* A hospital whose surveyed position lies more than 10 km outside the wilayat the report
  names is placed in that wilayat (An Nahdah and Al Masarra hospitals).
* Saham Hospital has no A&E row and Muqshin Hospital no clinic rows: both get the median
  of their level. The second "Saham EHC" dialysis row of Table 3-22 is Al Khaburah EHC
  (Arabic column).
* Under-13s are seen by paediatric services (`paediatric_age_max: 12`).
* Posts change hands every 10 years (`tenure_years`).
* Health centres: Table 7-20 prints visits by governorate only; each centre gets its
  governorate's mean.
* Six extended health centres absent from Table 7-16 get primary care clinics at the
  median volume.
* Specialists are split across the clinics of their unit by visits plus 150 visits per bed.
  The Internal Medicine row therefore also staffs the cardiology, endocrine, nephrology,
  gastroenterology and oncology clinics; the report does not give subspecialists.
* General practitioners of the national hospitals are all placed in accident and emergency.
* Subspecialty clinics without a visit table (chest medicine, rheumatology, infectious
  disease, haematology, genetics, palliative care, transplant) are placed at the hospitals
  named under `sites` in the catalogue.
* Residents use institutions of their own wilayat and governorate first. The report has no
  patient-flow table.
* Records before an institution opened use an institution of the same governorate that
  was open, otherwise the current one (rule suffix `+before_opening`; 2.9% of encounters
  in the 3,000-patient cohort, and their dates precede `organizations.YEAR_OPENED`). MOH services
  started in 1970; use `--years-of-history` if earlier records are unwanted.

## Limits

* Private, Royal Oman Police, Armed Forces, Diwan and university hospitals are not in the
  network. The report covers them only in aggregate.
* "As Suwaiq" has clinic visits in Table 7-18 but no institution in Chapter 3; those
  visits are not placed.
* No capacity model: a clinic never fills up, and waiting time depends only on the pathway
  settings.
* Visit dates follow the engine's weekly step, not clinic opening hours.
* Clinician names and identifiers are synthetic and do not identify real staff.
* Non-Omani cohorts (`--scope non_omani`, `total`) use the same MOH network, although most
  expatriates use private providers.
