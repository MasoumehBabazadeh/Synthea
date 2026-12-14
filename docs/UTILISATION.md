# Use of services: births, visits, referrals and outpatient episodes

How often the simulated Omani uses MOH services is fitted to the MOH Annual Health Report
2025. [Care network](CARE_NETWORK.md) decides *where* a visit takes place; this page covers
*how many* visits, births, referrals and episodes there are.

Tier A = printed in the report, B = official statistics from another source or derived from
printed figures, D = modelling assumption.

## Per-Omani basis

The report counts everyone seen in MOH institutions. The cohort is Omani.

* Visits by clinic type: 5.1 visits per Omani (Table 7-1) x the share of the clinic type in
  Table 7-9.
* Rates printed per 10,000 residents (outpatient morbidity, Tables 9-3 and 9-4) are
  multiplied, per sex and age band, by `N_all / (N_omani + r x N_non_omani)` with the
  population of Table 1-3. `r` is the ratio of non-Omani to Omani visits per person, printed
  by sex and age group in Table 7-2 (for example 0.1 against 3.7 for men aged 15-59). The
  factor is about 1.2 for children and 3.2 for men aged 30-39. `r` is applied to every
  condition (D).
* Counts without a nationality (dialysis, referrals, substance-use visits) are multiplied by
  the Omani share of visits, 95.7% (Table 7-1).
* Births are the exception: the target is the fertility of Omani women in the whole country
  (Table 1-2), not the deliveries in MOH institutions, so that a woman's obstetric history is
  right. Every simulated delivery takes place in an MOH hospital. MOH recorded 51,670
  deliveries of all nationalities in 2025 (Table 7-1), at most 17.0 per 1,000 Omanis against
  the 20.8 simulated, so about a fifth of the simulated MOH deliveries belong to other
  government and private hospitals.

## What is fitted

| Factor (`config/calibration/factors.yaml`) | What it changes | Target | Source |
|---|---|---|---|
| `fertility_<age>` (7 bands) | share of conceptions that go on, by age of mother | births per woman by age, at a total fertility rate of 2.8 | B: NCSI 2023 by age (`config/epidemiology/fertility.yaml`); A: Table 1-2 for the level |
| `dental_visits` | share of dental referrals that are attended | 0.172 dental clinic visits per Omani | A: Table 7-9 |
| `birth_spacing` | share of injectable users who stay on injections (the others take the pill) | 0.033 birth-spacing visits per Omani | A: Table 7-9 |
| `birth_spacing_review` | time between two choices of a method (x 12 months) | same, once `birth_spacing` is at its lower limit | A: Table 7-9 |
| `injuries` | yearly chance of an injury | injuries seen as outpatients, by age and sex | A: Tables 9-3, 9-4 |
| `otitis_media`, `lower_respiratory` | monthly chance of an ear infection and of acute bronchitis | otitis media and lower respiratory infections seen as outpatients | A: Tables 9-3, 9-4 |
| `end_stage_kidney` | monthly chance of going from stage 4 kidney disease to end-stage disease | 2,842 patients on haemodialysis | A: Table 7-1 |
| `addiction` | entry into opioid misuse | 5,205 visits for substance use | A: Table 8-41 |
| `referral_<clinic>` | referred share of first visits for the clinic's diagnoses | referrals to that department (six departments); visits of the clinic elsewhere | A: Figure 7-12; B: clinic visits |
| `followup_<clinic>` | specialist visits per referral (six departments; 3 elsewhere, D) | visits of that clinic | B: Tables 7-16 to 7-19 |
| `pathway_<clinic>` | share of patients with a pathway condition the clinic follows | visits of that clinic | B: Tables 7-16 to 7-19 |
| `outpatient_non_curative` | visits without a diagnosis, per classified episode of the report | 5.1 clinic visits per Omani | A: Table 7-1 |
| `outpatient_emergency` | share of added episodes seen in A&E | 0.331 A&E visits per Omani | A: Table 7-9 |

Notes on the targets:

* The specialist clinic tables (7-16 to 7-19) add up to 2,987,120 visits, the medical and
  surgical clinics of Table 7-9 to 2,214,629. A clinic's target is its share of the former
  applied to the latter, 26% below its printed figure; that is why it is tier B. The
  gynaecology target is the gynaecology clinics of Table 7-9 (A).
* Figure 7-12 prints referrals for the ten departments that receive most. Six can be compared
  with a simulated clinic (ophthalmology, orthopaedics, general medicine, ENT, general
  surgery, dermatology). Emergency, obstetrics and gynaecology, paediatrics and physiotherapy
  cannot: their simulated referrals come from other parts of the model.
* Children's surgical outpatients are counted with general surgery (not printed separately).
* A clinic's referred patients are fitted first; its pathway patients take what is left.
* The referred share of a diagnosis is a clinical assumption (`refer`, default 10%). The fit
  scales the shares of a clinic's diagnoses by at most 3.5; a department whose printed
  referrals cannot be reached that way is left short. Without the limit the fit referred
  half of all conjunctivitis to an ophthalmologist.
* For a clinic without printed referrals (gynaecology, urology) the referred share is fitted
  to the clinic's visits, and only when referred patients make up at least 30% of them.
* Nothing moves when the report implies fewer than 20 events in the fitting cohorts; the log
  says "kept". A factor changes at most fourfold per round.
* Rows marked `fitted = no` in `validation/utilisation.csv` have no factor of their own.

Changes that are not fitted:

* **Dialysis** only at end-stage kidney disease (upstream starts at stage 4), a session every
  62 hours (59 hours after the end of the last one): Table 7-1 prints 11.8 sessions per
  patient per month.
* **Kidney transplants** for a tenth of the patients with end-stage disease. Upstream
  transplants every patient about five years after stage 4, which ends dialysis. Oman did 38
  kidney transplants in 2025 (Table 8-55) for about 3,100 patients on dialysis (Tables 7-1,
  7-22); the share is derived from these figures and the model's survival on dialysis (D).
* **Kidney-disease symptom scores** are lowered (`chronic_kidney_disease.json`). Upstream
  resets four symptoms of up to 100 points every month; with a high total the engine sends
  the patient to urgent care once a week (up to 32 visits a year for one patient), and each
  such visit blocks the other visits of that week, dialysis included. This was the cause of
  dialysis patients receiving 4.7 sessions a month.
* **Contraception**: use of any method and of modern methods stays as set from MICS 2014;
  only the mix (injections against pills) and the time a woman keeps a method are fitted.
* **Opioids**: prescribing keeps its earlier setting (a tenth of upstream); only the two
  paths into misuse are fitted.
* **Allergen immunotherapy** for 5% of referred patients instead of 75%: the report lists no
  allergy clinic (D for the value).
* **Alpha thalassaemia** is no longer followed by a haematologist every six months
  (`config/care_pathways.json`): in this model the code is a carrier state held by 1.4% of
  the cohort. Sickle cell disease and beta thalassaemia major keep the pathway.

Refit with

```bash
python -m omansynth calibrate-utilisation -p 2000 --seeds $(seq 401 420) --workers 6
```

Step 1 (`--first-iterations`, default 3) runs without the outpatient modules and fits births
by age of mother, dental visits, birth spacing and injuries; it also measures the episodes
the disease modules already produce. Step 2 (`--iterations`, default 3) runs with the modules
and fits the rest. Factors and measured rates are staged under `build/` and written to
`config/calibration/` only when the fit has finished; every change is appended to
`config/calibration/calibration_history.csv`. One round on 20 cohorts of 2,000 takes about 12
minutes with six workers.

## Outpatient morbidity modules

The upstream disease modules produce few everyday presentations. Tables 9-3 and 9-4 print
outpatient morbidity per 10,000 population by condition, age band and sex. Three generated
modules add what is missing (`omansynth/build/morbidity.py`,
`config/epidemiology/outpatient_morbidity.yaml`).

**`oman_outpatient_morbidity.json`** draws every two weeks. For every row, age band and sex

    added = report rate (per Omani) - rate the other modules already produce

The rate already produced is measured on the last three years of cohorts without these
modules (`config/calibration/outpatient_existing.csv`; the simulated COVID-19 wave of 2021 is
left out). An episode is a diagnosis and a first visit, in general practice or, for the
row's `emergency` share, in accident and emergency. Per diagnosis the configuration gives:

* `weight`: share of the row among the diagnoses possible at that age. The report gives the
  row total only; the split is an assumption (D).
* `ages`: outside this range the diagnosis is not given (no irritable bowel syndrome before
  15, menstrual complaints from 12 to 50 or 52, presbyopia from 40).
* `pregnant: false`: not given during pregnancy (menstrual complaints).
* how long the problem stays open: 3, 6 or 9 days by default; `days` for longer ones (acne,
  kidney stone, haemorrhoids), closed by `oman_outpatient_course.json` with a weekly chance;
  `chronic` for those that stay (hearing loss, refractive error, hernia, irritable bowel
  syndrome, allergic rhinitis, alopecia). An open problem does not start a second time.
* `refer`: the share of first visits that are referred (default 10%, D), scaled per clinic by
  the fitted `referral_<clinic>` and never above 90%.

All 82 diagnosis codes are SNOMED CT International and were checked against the 2026-07-01
edition on a public terminology server.

Table 9-1 classifies 8,029,972 of the 16,123,944 outpatient visits of 2025; its footnote says
that attendance for "symptoms, signs and ill-defined conditions and non-curative reasons" is
not included. What the cohort still lacks to reach 5.1 visits per Omani is added as check-up
visits without a diagnosis in general practice (`outpatient_non_curative`).

**`oman_specialist_referral.json`** takes a referred patient through the specialist clinic
that owns the diagnosis (`config/care_routing/conditions.csv`, management `referral`): a
new-patient visit after the waiting time, then follow-up visits 4 to 12 weeks apart (D). The
waiting time is the 10th to 90th percentile of the average waits for a new outpatient visit
per hospital and quarter of 2025 (Figure 7-13: 2.2 to 10.6 weeks). The number of visits per
referral has the mean `followup_<clinic>` and is at most 8. The problem is closed at the last
visit unless it is chronic. A patient has one such referral at a time. Each referral has a
record in `referrals.csv`, ordered at the first visit in general practice by its clinician.

Before this design the fit sent the first visit itself to the specialist clinic; an
independent review found 96% of abdominal pain seen in a surgical clinic. Now every first
visit for these diagnoses is in general practice or accident and emergency.

Limits:

* The added visits carry a diagnosis but no prescription, test or procedure.
* The 2025 rates are used for every year of a patient's life.
* The diagnoses within a row, their age ranges, courses and referral shares are assumptions
  and have not been reviewed by a clinician.
* Rows that a disease module produces are not topped up or scaled down; they are compared
  with the report in `validation/utilisation.csv` (`fitted = no`). For long-term diseases
  the report does not say what counts as an episode, so those lines are indicative only.
* Sessions with a nurse, dietitian or health educator that the care-team model attaches to a
  visit are not counted as clinic visits.
* Three sub-rows keep their printed label although the label cannot be right
  ("Diseases of Appendix" at 201 per 10,000, "Meningitis, encephalitis & myelitis" at 49);
  they are treated as digestive and nervous-system complaints
  (`data/raw/moh_annual_report_2025/morbidity/NOTES.md`).
* The engine lets a patient have one open visit at a time; a draw that falls in an admission
  is taken a week later, so added rates come out slightly below the target.

## Result

`validation/utilisation.csv` in every Omani full-history run compares rates per person with
the report and says which rows have a fitted factor; `validation/care_delivery.csv` compares
shares.

Validation batch: 10,000 patients in five partitions (`-p 10000 -s 7 --batch-size 2000`), on
seeds not used for fitting. The factors were fitted on 20 cohorts of 2,000 (seeds 401-420).
Rates are per person per year unless stated.

Visits and events per person per year:

| Item | Report, per Omani | Simulated | Simulated / report | Fitted |
|---|---|---|---|---|
| All clinic visits | 5.10 | 5.08 | 1.00 | yes |
| General Practice Clinics | 3.02 | 3.02 | 1.00 | no |
| Medical and Surgical Clinics | 0.701 | 0.754 | 1.08 | partly |
| Child Health, Immunization and Paediatric Clinics | 0.543 | 0.520 | 0.96 | no |
| Accident & Emergency Clinics | 0.331 | 0.326 | 0.98 | yes |
| Ante & Post-Natal Clinics | 0.201 | 0.205 | 1.02 | no |
| Dental Clinics | 0.172 | 0.167 | 0.97 | yes |
| Gynaecology Clinics | 0.100 | 0.055 | 0.56 | partly |
| Birth Spacing Clinics | 0.033 | 0.034 | 1.02 | yes |
| Haemodialysis sessions | 0.126 | 0.123 | 0.98 | no |
| Patients on haemodialysis per 100,000 | 89.5 | 100.0 | 1.12 | yes |
| Visits for substance use | 0.0016 | 0.0040 | 2.50 | yes |
| Haemodialysis sessions per patient per month | 11.8 | 10.3 | 0.87 | no |

Births (last five years of the cohort):

| Item | Report, per Omani | Simulated | Simulated / report | Fitted |
|---|---|---|---|---|
| Births per 1,000 people | 20.8 | 22.1 | 1.06 | no |
| Total fertility rate | 2.80 | 2.94 | 1.05 | no |
| Deliveries in MOH institutions per 1,000 Omanis (all nationalities) | 17.0 | 22.1 | 1.30 | no |
| Births per woman per year, mothers 15-19 | 0.0038 | 0.0020 | 0.53 | yes |
| Births per woman per year, mothers 20-24 | 0.056 | 0.061 | 1.09 | yes |
| Births per woman per year, mothers 25-29 | 0.149 | 0.144 | 0.97 | yes |
| Births per woman per year, mothers 30-34 | 0.157 | 0.164 | 1.05 | yes |
| Births per woman per year, mothers 35-39 | 0.127 | 0.134 | 1.06 | yes |
| Births per woman per year, mothers 40-44 | 0.061 | 0.065 | 1.06 | yes |
| Births per woman per year, mothers 45-49 | 0.0067 | 0.017 | 2.51 | yes |

Referrals per person per year, by receiving department (Figure 7-12):

| Department | Report, per Omani | Simulated | Simulated / report | Fitted |
|---|---|---|---|---|
| Ophthalmology | 0.037 | 0.017 | 0.45 | yes |
| Orthopedics | 0.034 | 0.034 | 1.01 | yes |
| General Medicine | 0.032 | 0.030 | 0.94 | yes |
| ENT | 0.029 | 0.032 | 1.10 | yes |
| General Surgery | 0.022 | 0.021 | 0.95 | yes |
| Dermatology | 0.018 | 0.021 | 1.20 | yes |

Clinic visits per person by sex and age (Table 7-2), not fitted:

| Sex, age | Report, per Omani | Simulated | Simulated / report | Fitted |
|---|---|---|---|---|
| F 0-4 | 6.90 | 6.29 | 0.91 | no |
| F 15-59 | 6.00 | 5.74 | 0.96 | no |
| F 5-14 | 3.20 | 4.20 | 1.31 | no |
| F 60+ | 10.5 | 8.33 | 0.79 | no |
| M 0-4 | 7.70 | 6.58 | 0.85 | no |
| M 15-59 | 3.70 | 3.98 | 1.08 | no |
| M 5-14 | 3.70 | 4.41 | 1.19 | no |
| M 60+ | 9.90 | 7.85 | 0.79 | no |

New outpatient episodes per person per year by group of conditions (Tables 9-3, 9-4; last three years):

| Group | Report, per Omani | Simulated | Simulated / report | Fitted |
|---|---|---|---|---|
| Respiratory | 0.892 | 0.873 | 0.98 | yes |
| Ear | 0.059 | 0.056 | 0.95 | yes |
| Eye | 0.080 | 0.074 | 0.93 | yes |
| Digestive | 0.351 | 0.339 | 0.96 | yes |
| Circulatory symptoms | 0.023 | 0.020 | 0.89 | yes |
| Musculoskeletal | 0.216 | 0.212 | 0.98 | yes |
| Nervous and mental | 0.026 | 0.021 | 0.83 | yes |
| Urinary | 0.045 | 0.049 | 1.08 | yes |
| Female genital | 0.040 | 0.036 | 0.90 | yes |
| Breast | 0.0048 | 0.0043 | 0.90 | yes |
| Skin | 0.123 | 0.122 | 1.00 | yes |
| External causes | 0.030 | 0.029 | 1.00 | yes |
| Other communicable | 0.043 | 0.043 | 1.01 | yes |
| Other and unspecified | 0.293 | 0.283 | 0.97 | yes |
| Injuries | 0.049 | 0.046 | 0.95 | yes |

Rows produced by a disease module (not topped up; two have a fitted incidence):

| Row of Tables 9-3, 9-4 | Report, per Omani | Simulated | Simulated / report | Fitted |
|---|---|---|---|---|
| Otitis media | 0.019 | 0.019 | 0.99 | yes |
| Lower respiratory infections | 0.033 | 0.035 | 1.08 | yes |
| Asthma | 0.018 | 0.0011 | 0.06 | no |
| Oral Diseases | 0.049 | 0.167 | 3.43 | no |
| Hypertension and hypertensive diseases | 0.017 | 0.0041 | 0.24 | no |
| Diabetes & blood sugar related disorders | 0.027 | 0.015 | 0.55 | no |
| Iron & other deficiency anaemias | 0.0060 | 0.017 | 2.77 | no |
| Disorders of the thyroid and parathyroid glands | 0.011 | 0.0002 | 0.02 | no |
| Cataract | 0.0038 | 0.0000 | 0.00 | no |
| Glaucoma | 0.0044 | 0.0001 | 0.02 | no |
| Ischemic heart diseases | 0.0023 | 0.0018 | 0.78 | no |
| Cerebrovascular diseases | 0.0012 | 0.0002 | 0.17 | no |

Shares (`validation/care_delivery.csv`), half the summed absolute difference from the report:

| Comparison | Before any fitting | Now |
|---|---|---|
| Visits by clinic type, Table 7-9 | 27.2 points | 1.4 points |
| Specialist clinics by specialty, Tables 7-16 to 7-19 | 58.5 points | 8.2 points |
| Hospitals vs centres, Table 7-1 | 2.3 points | 1.6 points |

Plausibility checks on the same batch (`python scripts/plausibility_checks.py RUN_DIR`; an
independent review had found these wrong in the earlier design):

| Check | Result |
|---|---|
| Diagnoses of these modules outside their age range | 0 of 526,000 (the 174 such codes given to younger children were all recorded by the upstream COVID-19 module) |
| Female-only diagnoses in males | 0 |
| Menstrual diagnoses | ages 12.0 to 52.0 |
| Long-term problems closed after the visit | 0 of 9,688 |
| First visit of an added episode | general practice 86.4%, accident and emergency 13.5% |
| Referred share by diagnosis (first specialist visits / first visits in 2025) | conjunctivitis 11%, tonsillitis 17%, abdominal pain 20%, indigestion 26%, low back pain 30%, menorrhagia 65%, meibomian cyst 68% |
| Age of mother at delivery | mean 32.3; under 20: 1%, 20-29: 37%, 30-39: 52%, 40 and over: 10% |
| Women 15-49 with an open hormonal contraceptive prescription | 17% |
| Urgent-care visits | 0.05 per person; at most 7 for one patient (32 before) |

What does not fit:

* **Gynaecology clinics** reach 56% of the report. Forty per cent of gynaecological complaints
  are already referred; the cohort lacks the other work of these clinics (infertility, screening,
  follow-up after pregnancy loss).
* **Ophthalmology referrals** reach 45% of Figure 7-12. Real referrals are mostly for
  cataract, glaucoma, refraction and diabetic eye screening; in the simulation the yearly
  diabetic eye examination goes to the clinic without a referral record, and minor eye
  complaints are not referred to make up the number. Clinic visits match.
* **General medicine clinics** get their volume from referred everyday problems (indigestion,
  gastritis, chest pain, dizziness) with 4.4 visits per referral. In reality much of it is
  follow-up of long-term disease. Counts match; the case mix of the clinic does not.
* **Dialysis.** Patients receive 10.3 sessions a month in this batch (10.7 for those on
  dialysis all year in the fitting cohorts) against 11.8. The engine works in weekly steps and lets a patient have one open visit: a routine
  examination or a dental check-up blocks about two weeks of sessions, so every patient has
  one or two such gaps a year and a few have many (75 sessions in the year for one of ten
  patients here). Removing the gaps needs dialysis sessions generated in the Java extension.
  The number of patients is set from six fitting rounds pooled (single rounds of 40,000
  people have 27 to 47 patients).
* **Substance-use visits** are few (16 a year expected in 10,000 people) and come from a
  handful of patients; this batch has 40. The factor is the pooled value of eight fitting
  rounds (0.0107); the batch was run with 0.0171.
* **Births to mothers aged 45-49** are two to three times the target and those to mothers of
  15-19 uncertain: both are a few births. The age gate works at conception, so a woman who
  conceives at 44 delivers at 45.
* **Small specialist clinics.** Oncology has 2.9% of specialist visits against 0.6% reported
  and cardiology 1.9% against 2.5%, both with the pathway share at its lower limit;
  psychiatry 3.1% against 4.2%. Plastic and hand surgery have no visits: no module produces
  their conditions. Haematology, chest medicine and rheumatology have visits and no printed
  figure to compare with.
* **Visits by age** (Table 7-2, not fitted): children of 5-14 have 19 to 31% too many visits,
  people of 60 and over 21% too few, under-fives 9 to 15% too few.
* **Disease-module rows.** Oral diseases are 3.4 times the report's new episodes: every dental
  visit records a new diagnosis, while the report's dental clinic visits (fitted) are 3.5
  times its oral episodes. Anaemias are 2.8 times. Asthma, hypertension, diabetes, thyroid
  disease, cataract and glaucoma are far below: the simulation records a long-term disease
  once in a lifetime, the report counts new episodes each year.
* **Referrals at the end of the simulation.** A referral whose first specialist visit would
  fall after the reference date has no record, so referrals ordered in the last weeks are
  under-counted by about a tenth; the fitted referral shares make up for it.
* **MOH deliveries**: see "Per-Omani basis".
* The fitted groups of conditions are on average 3% below their target (the last point
  under "Limits").
