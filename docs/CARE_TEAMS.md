# Care teams in the Oman simulation

The default run simulates care during each patient's life. Start with a small population because the full export creates a text file for each encounter and a JSON module history for each patient.

```bash
python -m omansynth run -p 30 -s 42 --formats all --output-dir output/full
python -m omansynth run -p 200 -s 42 --formats csv --output-dir output/tables
python -m omansynth run -p 200 -s 42 --formats csv --no-care-teams --output-dir output/baseline
```

The third command retains the Oman population generator and disease modules while disabling specialist simulation. Use separate output folders. The original example under `examples/sample_200_patients` predates this feature and contains 198 exported patients. Regenerate to see specialist records.

## What runs inside Synthea

`OmanGenerator` extends the upstream Generator. Its updatePerson method attaches a new CareModule to each patient's currentModules before the simulation loop. Each step follows Synthea's disease modules. The module looks for an active chart condition attached to a real diagnosis encounter. It applies referral_probability once per eligible episode and role. The default is 1. The exporter also records the diagnosis encounter and available clinician for conditions without a referral. A hidden disease attribute or isolated risk factor cannot trigger the diabetes pathway. Diabetic kidney referrals also require an active recorded type 1 or type 2 diagnosis. The upstream modules can still record kidney disease earlier.

Each pathway visit names a clinic of the MOH care network (`clinic` in the JSON). The network chooses the institution and the clinician: the patient's health centre for nursing visits, a clinic of the home governorate for specialist visits, or the nearest clinic in the country when the governorate has none. All other encounters are attributed by the same network after the life is simulated. See [the care network](CARE_NETWORK.md) for institutions, staffing, routing rules and assumptions, all derived from the MOH Annual Health Report 2025. Staff have distinct identifiers, names, specialties and organizations. These names and simulated NPIs do not identify actual staff. `providers.csv` and `organizations.csv` list only clinicians and institutions that appear in the exported records, with activity counted from the exported encounters.

When an appointment is due, the module checks survival, record availability and encounter conflicts. It reserves a 30-minute ambulatory encounter, sets its clinician and reason, records services, and closes the encounter through HealthRecord.encounterEnd. This triggers normal claim costing and payer processing. A per-person HealthRecord subclass keeps closed specialist visits from becoming the fallback target for later, unrelated prescriptions. Only one new appointment is attempted per patient per simulation step. Dates reflect the engine timestep, not a real clinic's opening hours. There is no cross-patient capacity model. A post changes hands every 10 years, so a long-running referral can meet a successor.

Every visit records its purpose as a reason-for-visit observation. Dietetics measures simulated BMI, hypertension nursing records blood pressure and type 2 endocrinology records Synthea's current HbA1c estimate. When a matching diabetes stage and severity are available, endocrinology runs the upstream metabolic_syndrome/medications submodule. This can initiate or end medication. Synthea's existing lifecycle model uses active diabetes medications in subsequent HbA1c calculations. A review need not change treatment. No direct improvement in weight, HbA1c or complications is assumed from attending a visit.

## Editable scenarios

Edit [care_pathways.json](../config/care_pathways.json). The run copies the configuration to its output. No Java rebuild is needed for scheduling changes. The table lists the default roles. See the JSON for exact diagnosis codes, probabilities and timing. The transport_attendance_delta setting modifies attendance for people without vehicle access and defaults to zero.

| Pathway | Care roles |
|---|---|
| Diabetes | Diabetes nurse, Registered dietitian, Endocrinologist, Ophthalmologist |
| Diabetic kidney disease | Nephrologist |
| Chronic kidney disease stages 3 to 5 | Nephrologist, Renal nurse |
| Hypertension | Primary care nurse |
| Asthma | Respiratory nurse |
| Coeliac disease | Registered dietitian |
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
| Dementia | Community nurse |
| Chronic respiratory disease | Pulmonologist |
| Sleep apnoea | Pulmonologist |
| Pneumonia | Respiratory nurse |
| Chronic viral hepatitis | Hepatologist |
| Inflammatory bowel disease | Gastroenterologist |
| Reflux disease | Gastroenterologist |
| MASLD | Registered dietitian |
| Dyslipidaemia | Registered dietitian |
| Obesity | Registered dietitian |
| Haemoglobin disorders | Haematologist |
| G6PD deficiency | Genetics nurse |
| Iron deficiency anaemia | Primary care nurse |
| Glaucoma | Ophthalmologist |
| Psoriasis | Dermatologist |
| Inflammatory joint disease | Rheumatologist |
| Bone and joint disease | Orthopaedic specialist |
| Depression and anxiety | Psychiatrist |
| Bipolar disorder | Psychiatrist |
| Polycystic ovary syndrome | Gynaecologist |
| HIV | Infectious disease specialist |
| Developmental support | Community nurse |
| Early chronic kidney disease | Renal nurse |

For diabetes the initial targets are 7, 14, 28 and 90 days after recognition, respectively. A zero repeat interval means one visit. A follow-up is scheduled from the previous completed visit. A resolving condition stops future appointments. An order can remain pending when the record ends. The default attendance rate is 0.777. Hospital appointments use a lookup by elapsed days from booking, and an explicit visit-level attendance value takes precedence. Remove the hospital bands and visit overrides to use a single rate for all appointments. A missed visit is rebooked after retry_days. The default education_attendance_delta is zero. A positive value increases diabetes attendance after nurse education, capped at 1. Medication review can be disabled with medication_review.

See [calibration evidence and validation](CARE_CALIBRATION.md). Referral eligibility, specific clinical schedules, costs and treatment effects remain scenario choices. The same seed can yield different patients or disease trajectories when more encounters consume random draws. Revalidate population-level targets for the selected configuration. Avoid interpreting differences between runs as causal effects. The implementation supports the pipeline's unified record mode. The upstream split-record and loss-of-care modes are unsupported.

## Data and joins

The encounter, practitioner, observations, medication orders and billing rows originate in Synthea. The Java patient exporter records accepted patients in `care_events.ndjson`. The Python export step writes the following views and attaches R4 CareTeam and ServiceRequest resources to native patient bundles. It links the native Encounter to the order through basedOn. It creates no encounters or claims.

| CSV table | Join or interpretation |
|---|---|
| care_teams | One episode of a long-term or pathway condition. DIAGNOSIS_ENCOUNTER joins encounters.Id. MEMBERS counts distinct clinicians. Self-limiting conditions have no team. |
| care_team_members | TEAM joins care_teams.Id and PROVIDER joins providers.Id. One row per clinician and role who saw the patient for the condition, with SPECIALITY, ORGANIZATION, ENCOUNTERS, START and LAST_SEEN. STOP is the last visit for a member not seen in the final two years of the episode, else the team's STOP; care_teams.CURRENT_MEMBERS counts the members still current. DIAGNOSING marks the clinician who recorded the diagnosis. |
| referrals | REFERRER is the diagnosing clinician. PROVIDER is the clinician first seen, or the one booked while the order is pending. FIRST_VISIT can be empty for pending or closed orders. Rows with an empty TEAM are referrals of a single outpatient problem to a specialist clinic ([use of services](UTILISATION.md)): they have no care team and no row in specialist_visits; the visits are the encounters of that patient with the same reason at that clinic. |
| encounter_services | One row per encounter: clinic, care level, institution level and the routing rule that decided. ENCOUNTER joins encounters.Id. |
| facility_clinics | The network used by the run: clinics per institution with reported 2025 visits, beds and clinician posts. |
| specialist_visits | One row per completed visit. ENCOUNTER joins encounters.Id and claims.APPOINTMENTID. REFERRAL joins referrals.Id. |
| missed_visits | Attempts with no completed encounter or charge. An empty table is expected at full attendance. |

Do not append specialist_visits to encounters. The same visit is already present. Claims can include additional medication claims per appointment. Use patient and encounter IDs to link documents across formats since some Oman demographic adjustments apply only to CSV. For complete longitudinal joins, keep years_of_history at zero and retain all CSV tables. With a shorter observation window the original diagnosis or staff references can predate the retained records. FHIR uses the native transaction bundle's practitioner and organization identifier references. Validate against the target server's profile before import.

The expanded export includes CSV and expenses, FHIR R4 patient and facility resources, C-CDA, native JSON and module histories, clinical notes, symptoms, text by patient and encounter, and metadata. It omits legacy FHIR versions and separate US administrative export systems. Prefer CSV for large cohorts. Runs use one generation thread to reduce missing-patient errors with some engine releases.

## Verification and rebuilding

The extension JAR is prebuilt. For a source rebuild use JDK 17+ and point SYNTHEA_JAR at the engine you will run.

```bash
export SYNTHEA_JAR="$PWD/engine/synthea-with-dependencies.jar"
bash java/build.sh
python -m pytest -q
```

Setting SYNTHEA_JAR enables the integration test. It checks the population, recorded diagnoses, that every encounter has an MOH institution, a clinic and a listed clinician of that institution, specialist visit times, billing, prescription attribution and FHIR links. `tests/test_network.py` checks the network against the report tables without the engine. The pipeline reports incomplete populations and missing expected exports. Check the engine SHA-256 warning before comparing results across releases.
