# Methods

## 1. Simulation and evidence

OmanSynth runs the Synthea Java engine with local geography, provider, payer and clinical resources. Python builds the resource overlay and disease modules. The Java extension samples demographics, simulates care during each patient's life and exports additional records. The [module inventory](MODULES.md) describes the default build. Each run saves its own `module_manifest.json`.

Evidence labels identify official Omani statistics (A), Omani literature (B), regional estimates (C) and modeling assumptions (D). A source may support only part of a module. Check primary publications before citing literature estimates. See [data sources](DATA_SOURCES.md) for provenance.

## 2. Population

The 2025 population estimate starts from the 2021 Omani age and sex counts in the National Cancer Registry report. The [population script](../omansynth/data_prep/population.py) ages the cohorts using estimated survival, adds live births for 2022–2025 and adjusts the result to the 2025 broad age shares and total of 3,039,349 Omani nationals. The resulting [five-year age bands](../data/derived/population_omani_2025_by_age_sex.csv) are sampling inputs. Individual runs vary with sampling and survival.

Within the open 85+ band the simulator gives each successive year 0.88 times the previous year's weight, ending at 100. This follows the projection's tail assumption for both citizens and expatriates. The cap describes the model's support. It does not estimate a maximum human lifespan. Birthdays use whole UTC calendar days. The social profile reports completed birthdays at the snapshot or death, whichever comes first.

The reference tables cover 11 governorates, 62 wilayats and 44 hospitals. In the CSV export, `CITY` represents the wilayat and `COUNTY` the governorate. The simulated network adds primary care facilities. Payer and plan definitions approximate coverage. A plan in the configuration does not establish that a particular person received that coverage.

See [population and social conditions](OMAN_LOCALIZATION.md#population-care-and-social-conditions) for nationality, geography, survey eligibility and assumptions about social determinants.

## 3. Cardiometabolic models

The model uses age- and sex-specific estimates from Oman STEPS 2025 to inform the [cardiometabolic settings](../config/epidemiology/cardiometabolic.yaml). Converting cross-sectional prevalence into a cumulative onset curve is an assumption. The generator samples onset within age bands. Survival, diagnosis and competing conditions affect the prevalence observed at the cutoff.

* Hypertension and type 2 diabetes have separate onset and detection logic. Detection can occur later, including at wellness reviews for diabetes. The model compares recorded diagnoses with self-reported diagnosis targets.
* The [anthropometry settings](../config/epidemiology/anthropometry.yaml) adjust adult weight gain and model additional relative changes at ages 20 and 35. Obesity measures use the latest eligible BMI observation.
* The lifestyle module changes smoking and alcohol assumptions. Cardiovascular event probabilities use scaled upstream risk equations. Kidney disease progression also retains upstream assumptions.

The [measurement module](../java/src/main/java/om/synthea/care/Measurements.java) applies the following simulation assumptions before export. These rules lack Omani clinical calibration.

* The pinned engine subtracts fixed medication effects from HbA1c, including six percentage points for prandial insulin. The extension reconstructs the untreated draw, then models diminishing returns. If the patient's first simulated healthy value is F (fallback 5%), untreated HbA1c is F + H and the sum of active medication reductions is E, the target is F + H²/(H + E). The previous value approaches the target with a 30-day half-life during prediabetes and diabetes. The response curve, baseline and timing are assumptions. Do not infer drug effectiveness from these trajectories.
* The engine draws HDL of its most severe diabetes stratum from 0 to 10 mg/dL. That stratum is mapped to 1 to 10 mg/dL so that no value is exported as zero, and LDL is adjusted by the same amount.
* An incompatible lipid draw triggers a redraw of total cholesterol within the same engine stratum, retaining HDL and triglycerides. LDL still uses the engine's formula. High triglycerides limit its interpretation.
* The generator skips weight shocks at ages 20 and 35 that would imply BMI outside 13–70 and updates BMI with weight. Simultaneous height and weight determine measured BMI. For paired blood pressures less than 10 mmHg apart or reversed, the simulator retains approximate mean arterial pressure and samples a pulse pressure around 40 mmHg (SD √89, restricted to 10–80). This can suppress real extremes.
* Stage 5 clearance uses the kidney module's 5–14 interval. For simultaneous renal results in adults, the first eGFR drives paired creatinine through the inverse IDMS MDRD formula, using age and sex without a race coefficient. Some upstream modules label eGFR in mL/min instead of normalized units. These modeled pairs cannot validate clinical renal equations.
* A backdated medication stop that precedes the current order becomes a cancellation at the order start. Same-instant medication records can also represent administrations.
* A module that closes a problem also closes whatever episode of that code is open. When the open episode begins after the closing module's clock (another module started it later in the same weekly step), it is left open for its own module to close. Without this rule about one condition in 5,000 patients stopped before it started.
* Normally distributed durations in the upstream modules have no lower limit (transcatheter aortic valve implantation: mean 62 minutes, SD 28), so about one such procedure in a hundred ended before it started. Where a negative draw is more likely than one in a million, the build sets the lower limit to a quarter of the mean (16 states in 9 modules, listed as `bounded_durations` in the module manifest). The limit is an assumption.
* The engine certifies a death that is scheduled inside its last weekly step, up to six days after the reference date, for a patient who is alive on that date. Encounters dated after the reference date are removed from the record of a living patient. The payer totals in `payers.csv` still include the cost of the removed certificate (about one patient in 40,000).

## 4. Genetics and consanguinity

The [genetics model](../config/epidemiology/genetics.yaml) uses reported spouse relationships as a proxy for parental relationships. It samples first-cousin, other related and unrelated parents with probabilities of 30.1%, 16.6% and 53.3% for Omani nationals. The model applies an inbreeding coefficient and background term when sampling haemoglobin and G6PD genotypes. Other population groups have separate settings.

The model includes newborn, premarital and incidental detection. The screening dates and probabilities are assumptions. [Expected genotype frequencies](PARAMETERS.md#genetics-consanguinity-adjusted) describe the model before clinical detection and survival.

## 5. Other conditions

* [Generated chronic conditions](../config/epidemiology/chronic_conditions.yaml) include dyslipidaemia, MASLD, vitamin D deficiency, iron deficiency anaemia, type 1 diabetes, coeliac disease, PCOS, autism and Down syndrome. Tests, treatment and follow-up vary by condition.
* The [cancer model](../omansynth/build/cancer.py) divides pooled 2020 and 2021 cases by twice the 2021 population in each age and sex stratum. It converts cumulative hazard to risk using `1 − exp(−hazard)`. The registry informs 13 generated modules and the breast and prostate cancer models.
* The [TIET-AI additions](../modules/vendor/tietai/NOTICE.md) use local onset rules for 14 modules. Pneumonia retains upstream onset. The [tuning configuration](../config/epidemiology/module_tuning.yaml) lists other upstream modules that are adjusted or disabled. An exclusion does not imply zero prevalence in Oman.

## 6. Ground truth

With ground truth enabled, `ground_truth_attributes.csv` contains a simulation snapshot for each exported patient. The derived `ground_truth_conditions.csv` includes supported conditions where the simulation flag or a recorded diagnosis is present. It distinguishes simulated status, diagnosis, first recorded date and undiagnosed status.

These flags are simulation labels. Exclude them and future events from prediction inputs. With run metadata available, the dashboard and validation omit end-of-run truth when the requested date differs from the snapshot. Retain `run_summary.json` alongside the CSV directory.

## 7. Calibration and validation

[Targets](../config/targets.yaml) specify the population, measure, source and weight for each comparison. Date filters include the entire reference day in UTC. The total diabetes measure counts people with either type 1 or type 2 diabetes once. Recorded diagnosis, active condition, genotype, simulated status and measured risk have different definitions.

The calibration command pools eligible counts across seeds and updates factors using the target-to-simulation ratio raised to a damping exponent. It excludes aggregate 18+ rows from fitting. The default damping is 0.8. The [current factors](../config/calibration/factors.yaml) used 0.65. Calibration writes the factors and history to disk.

For CSV runs with validation enabled, inspect `validation/validation_report.md` and `validation/validation_prevalence.csv`. The reported weighted mean absolute error uses eligible comparisons, including overlapping age groups. In mixed runs, only identifiable Omani nationals contribute to citizen targets. If none are identifiable the report explains why scoring was skipped.

The dashboard calculates clinical measures from exported tables. The care and localization panels also read roster, module, engine and validation information. Wilson intervals reflect sampling uncertainty within a run. Compare multiple seeds to assess variation between runs.

The [CSV audit](../omansynth/analysis/quality.py) checks patient and encounter keys, birth and death dates, completed age, social snapshot consistency, event dates, reversed periods, selected costs, finite numeric results, percentages, scores and units. It also compares blood pressure components, BMI and paired creatinine for the same patient, encounter and timestamp. A BMI difference greater than one point is a blocking error. Date-only records use calendar-day precision. Death certification and the associated cause-of-death observation may occur after death but must respect the snapshot.

The `BANDS` table defines engineering review bands for selected measurements. These are not diagnostic thresholds. HbA1c (LOINC 4548-4) must be numeric and expressed in percent within 3–20 for this model. Other positive outliers generally trigger review. Numeric coverage and band coverage appear separately in `quality_summary.json`. Each issue identifies its source table and CSV record number, counting the header as row 1. One record can trigger multiple rules. The audit checks the tables present and cannot establish completeness or clinical validity.

The upstream exporter dates annual QALY, DALY and QOLS scores on birthdays and checks the computer clock. For new runs with an explicit cutoff, future annual scores beyond death or the snapshot move to `validation/excluded_annual_scores.csv` when present. The separate audit command leaves input data intact. It reports clinical events outside their linked visit's calendar days for review. Check the specialist extract for stricter timing rules.

## 8. Known limitations

* [Historical validation](VALIDATION.md) and comparisons with fitting targets cannot establish external validity. Rare conditions and small subgroups can have unstable estimates. Check subgroup denominators, comorbidity, missingness and outcomes against independent local data.
* Older exports can contain implausible HbA1c values, reversed blood pressure and inconsistent BMI. The dashboard excludes a failed latest HbA1c result without substituting an earlier value. Regenerate data before evaluation. The automatic record audit covers CSV exports. Other formats require their own validation.
* Encounter links establish visit responsibility. Events can have later timestamps than the visit, and individual prescribers and laboratory performers require separate evidence. See the [specialty audit](CARE_TEAMS.md#audit-specialty-assignments).
* Claim amounts use model units. Patient expenses and premiums can all be zero. Estimating household spending by condition requires local prices, benefit rules, payments and a method for allocating shared charges. Disability measures describe health loss separately.
* Use of services is fitted to national rates per Omani in the MOH Annual Health Report 2025. Gynaecology clinic visits, ophthalmology referrals, dialysis sessions per patient and several small specialist clinics do not reach the report, and visits by age are not fitted. See [what does not fit](UTILISATION.md#result).
* Some upstream models retain international practice patterns. Native document formats may differ from localized CSV labels. Validate FHIR resources against the intended receiving system.
