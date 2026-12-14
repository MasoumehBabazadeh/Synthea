# Care teams in the Oman simulation

Care teams are enabled by default. The examples below use separate directories to compare runs with and without the care module.

```bash
python -m omansynth run -p 200 -s 42 --formats csv --output-dir output/tables
python -m omansynth run -p 200 -s 42 --formats csv --no-care-teams --output-dir output/baseline
```

## What runs inside Synthea

`OmanGenerator` extends the upstream Generator. Its updatePerson method attaches a new CareModule to each patient's currentModules before the simulation loop. Each step follows Synthea's disease modules. The module looks for an active chart condition attached to a recorded diagnosis encounter. It applies referral_probability once per eligible episode and role. The default is 1. The exporter also records the diagnosis encounter and available clinician for conditions without a referral. A hidden disease attribute or isolated risk factor cannot trigger the diabetes pathway. Diabetic kidney referrals also require an active recorded type 1 or type 2 diagnosis. The upstream modules can still record kidney disease earlier.

Each pathway visit names a clinic of the MOH care network (`clinic` in the JSON). The network chooses the institution and the clinician: the patient's health centre for nursing visits, a clinic of the home governorate for specialist visits, or the nearest clinic in the country when the governorate has none. All other encounters are attributed by the same network after the life is simulated. See [the care network](CARE_NETWORK.md) for institutions, staffing, routing rules and assumptions, all derived from the MOH Annual Health Report 2025. Staff have distinct identifiers, names, specialties and organizations. These names and simulated NPIs do not identify actual staff. `providers.csv` and `organizations.csv` list only clinicians and institutions that appear in the exported records, with activity counted from the exported encounters.

### Clinical responsibility and hospital selection

The 2025 Oman Ministry of Health Annual Health Report supplies three different kinds of evidence.

* Table 4-6 (PDF page 134) counts 4,643 GPs, 2,495 specialists, 772 consultants and 17,416 nurses (`staffing` in the JSON). These national headcounts include ward nurses, whom the simulation does not model. The care network builds its roster from the posts of each institution and clinic instead, and the dashboard shows the national ratios next to it for reference. Table 4-13 (pages 150–151) describes specialty categories using a different total.
* Tables 7-17 and 7-18 (PDF pages 239–241) give outpatient clinic visits by hospital. `clinic_visits_2025` contains the positive cells for selected services at 19 hospitals, under the names the care network uses. The care network reads the same tables for every institution, with Tables 7-16 and 7-19 for extended health centres and local hospitals. `tests/test_network.py` compares the two transcriptions cell by cell: 134 cells agree. Three dental cells of Table 7-18 had been entered one hospital too far (Samail 6,120, Sinaw 8,148, Bahla none) and were corrected against the page. "As Suwayq Hospital" has 935 visits in Table 7-18 and no institution in Chapter 3, so the network places no visits there.
* Table 7-8 (PDF page 224) gives 5.1 MOH outpatient visits per Omani national in 2025. The dashboard uses this as a comparison for 2025 onward. The 2024 benchmark remains available for earlier runs.

Two tables say which specialty is responsible for a diagnosis, and both are used.

* `lead_specialty` names the specialty that heads a pathway. Every pathway has a hospital visit with that specialist. `encounter_specialties` does the same for selected dental and obstetric reasons. `adult_visit` moves the assessment to adult services at 18.
* `config/care_routing/conditions.csv` names, for about 370 diagnoses, the clinic that owns the visits the disease modules create, and how much of that care stays in general practice. The share that reaches the specialist clinic is fitted to the visits each clinic reports ([use of services](UTILISATION.md)).

The network decides the clinic, institution and clinician of every encounter. A visit for hypertension is therefore usually a general practice visit, and the internist heads the pathway through the scheduled assessment. An earlier version sent every ambulatory, outpatient and virtual visit with a mapped reason to the hospital lead. The network replaces that rule because the report counts antenatal, birth spacing and most dental visits in primary care clinics (Table 7-9) and prints the visits of each specialist clinic, to which the shares are fitted. The two tables agree on the clinic for all but eight diagnoses, which the tests pin: acute leukaemias and myeloma (oncologist heads the pathway, haematology clinic owns the visits), bladder cancer (urology), osteoporosis (general medicine), autism and attention deficit disorder (psychiatry) and cerebral palsy (neurology). Two more differ in specialty within one row of the report's tables: pneumonia (pulmonologist) and iron deficiency anaemia (haematologist) are routed to the general medicine clinic, where the report counts those outpatients. In the network a child up to 12 is seen at the paediatric clinic whatever the lead, and antenatal, birth spacing and dental care are primary care clinics as in Table 7-9. These are assumptions requiring review with local clinicians.

Scheduled referral visits retain their designated physician, nursing or dietetic role unless the network substitutes a clinic, in which case the visit carries the title of the clinician seen. A clinician can order follow-up with the same clinician. Count distinct referring and receiving providers when measuring transfers between clinicians.

When an appointment is due, the module checks survival, record availability and encounter conflicts. It reserves a 30-minute ambulatory encounter, sets its clinician and reason, records services, and closes the encounter through HealthRecord.encounterEnd. This triggers normal claim costing and payer processing. A per-person HealthRecord subclass keeps closed specialist visits from becoming the fallback target for later, unrelated prescriptions. Only one new appointment is attempted per patient per simulation step. Dates reflect the engine timestep, not a real clinic's opening hours. There is no cross-patient capacity model. A post changes hands every 10 years, so a long-running referral can meet a successor.

Every visit records its purpose as a reason-for-visit observation. Dietetics measures simulated BMI, hypertension nursing records blood pressure and type 2 endocrinology records Synthea's current HbA1c estimate. When a matching diabetes stage and severity are available, endocrinology runs the upstream metabolic_syndrome/medications submodule. This can initiate or end medication. Synthea's existing lifecycle model uses active diabetes medications in subsequent HbA1c calculations. A review need not change treatment. No direct improvement in weight, HbA1c or complications is assumed from attending a visit.

## Editable scenarios

Edit [care_pathways.json](../config/care_pathways.json). The run copies the configuration to its output. No Java rebuild is needed for scheduling changes. The table lists the default roles. See the JSON for exact diagnosis codes, probabilities and timing. The transport_attendance_delta setting modifies attendance for people without vehicle access and defaults to zero.

| Pathway | Care roles |
|---|---|
| Diabetes | Diabetes nurse, Registered dietitian, Endocrinologist, Ophthalmologist |
| Diabetic kidney disease | Nephrologist |
| Chronic kidney disease stages 3 to 5 | Nephrologist, Renal nurse |
| Hypertension | Primary care nurse, Internist |
| Asthma | Respiratory nurse, Pulmonologist |
| Coeliac disease | Registered dietitian, Gastroenterologist |
| Cirrhosis | Hepatologist |
| Epilepsy | Neurologist |
| Cancer | Oncologist, Oncology nurse |
| Coronary disease | Cardiologist |
| Heart failure | Cardiologist |
| Atrial fibrillation | Cardiologist |
| Valvular heart disease | Cardiologist |
| Stroke | Neurologist |
| Parkinson disease | Neurologist |
| Multiple sclerosis | Neurologist |
| Migraine | Neurologist |
| Dementia | Community nurse, Neurologist |
| Chronic respiratory disease | Pulmonologist |
| Sleep apnoea | Pulmonologist |
| Pneumonia | Respiratory nurse, Pulmonologist |
| Chronic viral hepatitis | Hepatologist |
| Inflammatory bowel disease | Gastroenterologist |
| Reflux disease | Gastroenterologist |
| MASLD | Registered dietitian, Hepatologist |
| Dyslipidaemia | Registered dietitian, Internist |
| Obesity | Registered dietitian, Endocrinologist |
| Haemoglobin disorders | Haematologist |
| G6PD deficiency | Genetics nurse, Haematologist |
| Iron deficiency anaemia | Primary care nurse, Haematologist |
| Glaucoma | Ophthalmologist |
| Psoriasis | Dermatologist |
| Inflammatory joint disease | Rheumatologist |
| Bone and joint disease | Orthopaedic specialist |
| Depression and anxiety | Psychiatrist |
| Bipolar disorder | Psychiatrist |
| Polycystic ovary syndrome | Gynaecologist |
| HIV | Infectious disease specialist |
| Developmental support | Community nurse, paediatrician before 18 or internist from 18 |
| Early chronic kidney disease | Renal nurse, Nephrologist |

For developmental support the modeled transition to adult internal medicine occurs at 18. A first assessment delayed across that birthday is reassigned and its missed attempts remain on the order. This cutoff and specialty are assumptions for clinical review. The Annual Health Report does not specify them.

The diabetes scenario schedules a nurse at 7 days, a dietitian at 14 days, an endocrinologist at 28 days and an ophthalmologist at 90 days after recognition. A zero repeat interval means one visit. A follow-up is scheduled from the previous completed visit. A resolving condition stops future appointments. An order can remain pending when the record ends. The default attendance rate is 0.777. Hospital appointments use a lookup by elapsed days from booking, and an explicit visit-level attendance value takes precedence. Remove the hospital bands and visit overrides to use a single rate for all appointments. A missed visit is rebooked after retry_days. The default education_attendance_delta is zero. A positive value increases diabetes attendance after nurse education, capped at 1. Medication review can be disabled with medication_review.

See the [historical attendance study](CARE_CALIBRATION.md). Referral eligibility, specific clinical schedules, costs and treatment effects remain scenario choices. The same seed can yield different patients or disease trajectories when more encounters consume random draws. Revalidate population-level targets for the selected configuration. Avoid interpreting differences between runs as causal effects. The implementation supports the pipeline's unified record mode. The upstream split-record and loss-of-care modes are unsupported.

## Data and joins

The encounter, practitioner, observations, medication orders and billing rows originate in Synthea. The Java patient exporter records accepted patients in `care_events.ndjson`. The Python export step writes the following views and attaches R4 CareTeam and ServiceRequest resources to native patient bundles. It links the native Encounter to the order through basedOn. It creates no encounters or claims.

| CSV table | Join or interpretation |
|---|---|
| care_teams | One episode of a long-term or pathway condition. DIAGNOSIS_ENCOUNTER joins encounters.Id. MEMBERS counts distinct clinicians. Self-limiting conditions have no team. |
| care_team_members | TEAM joins care_teams.Id and PROVIDER joins providers.Id. One row per clinician and role who saw the patient for the condition, with SPECIALITY, ORGANIZATION, ENCOUNTERS, START and LAST_SEEN. STOP is the last visit for a member not seen in the final two years of the episode, else the team's STOP; care_teams.CURRENT_MEMBERS counts the members still current. DIAGNOSING marks the clinician who recorded the diagnosis. |
| referrals | REFERRER is the diagnosing clinician. PROVIDER is the clinician first seen, or the one booked while the order is pending. ORDER_KIND distinguishes same-clinician follow_up from referral to another clinician or unknown origin. FIRST_VISIT can be empty for pending or closed orders. Rows with an empty TEAM are referrals of a single outpatient problem to a specialist clinic ([use of services](UTILISATION.md)): they have no care team and no row in specialist_visits; the visits are the encounters of that patient with the same reason at that clinic. |
| care_team_encounters | Join PATIENT and ENCOUNTER to observations, medications, procedures and conditions within a partition. TEAM joins care_teams.Id. LINK identifies a diagnosis, referral or matching reason during one active episode. |
| encounter_services | One row per encounter: clinic, care level, institution level and the routing rule that decided. ENCOUNTER joins encounters.Id. |
| facility_clinics | The network used by the run: clinics per institution with reported 2025 visits, beds and clinician posts. |
| specialist_visits | One row per completed visit. ENCOUNTER joins encounters.Id and claims.APPOINTMENTID. REFERRAL joins referrals.Id. |
| missed_visits | Attempts with no completed encounter or charge. An empty table is expected at full attendance. |

Count encounters by distinct encounter ID within each partition. One encounter may involve multiple episodes. Use the event's own code or reason for attribution when available. The encounter clinician identifies responsibility for the visit. Individual lab performers and medication authors require additional evidence. The CSV provider and organization encounter counts reflect retained encounters after assignment. Native procedure and revenue counters follow upstream accounting. Claims can include additional medication claims per appointment. Use patient and encounter IDs to link documents across formats since some Oman demographic adjustments apply only to CSV. For complete longitudinal joins, keep years_of_history at zero and retain all CSV tables. With a shorter observation window the original diagnosis or staff references can predate the retained records. FHIR uses the native transaction bundle's practitioner and organization identifier references. Validate against the target server's profile before import.

## Audit specialty assignments

Run the audit on a complete CSV run or batch with care teams enabled. Choose a fresh filename for the optional linked event extract.

```bash
python scripts/specialty_coverage.py output/tables --linked-events output/tables/specialist_events.csv > output/tables/specialty_coverage.csv
```

* `specialty_coverage.csv` groups results by SNOMED code. "Pathway or service" names the care pathway, "Direct service" for the dental and obstetric reason codes, or "Network routing" for a diagnosis without a pathway, whose clinic comes from `config/care_routing/conditions.csv`. In the example every recorded diagnosis falls under one of the three. Patient counts are distinct within each code. Visit counts use primary reasons and scheduled visits across all roles. "Direct visits" are visits for a mapped reason that the lead specialty handled; the last column counts all visits for that reason in any clinic, so the two give the share the network left with the lead. Four columns compare diagnosis rows and explicit medication indications with the lead specialty across all settings. A difference may reflect shared care, a secondary diagnosis or care outside the routing rules.
* `specialist_events.csv` selects encounters with a single linked team, the configured lead, a compatible reason and events within the visit. Condition dates have day precision. Medications and procedures require a matching indication. Observations marked `encounter_only` establish visit association. The extract excludes visit-reason observations and HbA1c that fails the 3–20% model check or has incompatible units. It is unsuitable for estimating prevalence or treatment rates.
* Use `PARTITION`, `TABLE` and `DATA_ROW` to locate the original record. Data rows start at 1 after the header.

The audit checks that every clinician works at an institution of the network with a clinic of that specialty, the age transition of scheduled assessments, clinician and facility links, and claim consistency. It cannot establish clinical appropriateness or individual authorship. See [test and rebuild instructions](../README.md#inspect-results-and-run-tests).

Setting SYNTHEA_JAR enables the integration test. It checks the population, recorded diagnoses, that every encounter has an MOH institution, a clinic and a listed clinician of that institution, specialist visit times, billing, prescription attribution and FHIR links. `tests/test_network.py` checks the network against the report tables without the engine. The pipeline reports incomplete populations and missing expected exports. Check the engine SHA-256 warning before comparing results across releases.
