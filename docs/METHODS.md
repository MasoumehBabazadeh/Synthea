# Methods

## 1. Simulation and evidence

OmanSynth runs the Synthea Java engine with local geography, provider, payer and clinical resources. Python builds the resource overlay and disease modules. The Java extension samples demographics, simulates care during each patient's life and exports additional records. The [module inventory](MODULES.md) describes the default build. Each run saves its own `module_manifest.json`.

Evidence labels identify official Omani statistics (A), Omani literature (B), regional estimates (C) and modeling assumptions (D). A source may support only part of a module. Check primary publications before citing literature estimates. See [data sources](DATA_SOURCES.md) for provenance.

## 2. Population

The 2025 population estimate starts from the 2021 Omani age and sex counts in the National Cancer Registry report. The [population script](../omansynth/data_prep/population.py) ages the cohorts using estimated survival, adds live births for 2022–2025 and adjusts the result to the 2025 broad age shares and total of 3,039,349 Omani nationals. The resulting [five-year age bands](../data/derived/population_omani_2025_by_age_sex.csv) are sampling inputs. Individual runs vary with sampling and survival.

The reference tables cover 11 governorates, 62 wilayats and 44 hospitals. In the CSV export, `CITY` represents the wilayat and `COUNTY` the governorate. The simulated network adds primary care facilities. Payer and plan definitions approximate coverage. A plan in the configuration does not establish that a particular person received that coverage.

See [population and social conditions](OMAN_LOCALIZATION.md#population-care-and-social-conditions) for nationality, geography, survey eligibility and assumptions about social determinants.

## 3. Cardiometabolic models

The model uses age- and sex-specific estimates from Oman STEPS 2025 to inform the [cardiometabolic settings](../config/epidemiology/cardiometabolic.yaml). Converting cross-sectional prevalence into a cumulative onset curve is an assumption. The generator samples onset within age bands. Survival, diagnosis and competing conditions affect the prevalence observed at the cutoff.

* Hypertension and type 2 diabetes have separate onset and detection logic. Detection can occur later, including at wellness reviews for diabetes. The model compares recorded diagnoses with self-reported diagnosis targets.
* The [anthropometry settings](../config/epidemiology/anthropometry.yaml) adjust adult weight gain and model additional relative changes at ages 20 and 35. Obesity measures use the latest eligible BMI observation.
* The lifestyle module changes smoking and alcohol assumptions. Cardiovascular event probabilities use scaled upstream risk equations. Kidney disease progression also retains upstream assumptions.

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

## 8. Known limitations

* [Historical validation](VALIDATION.md) and comparisons with fitting targets cannot establish external validity. Rare conditions and small subgroups can have unstable estimates. Check subgroup denominators, comorbidity, missingness and outcomes against independent local data.
* Medication effects can produce implausible HbA1c readings below 1%. Raw CSVs retain these results. The dashboard excludes affected latest adult results from HbA1c prevalence calculations. Check `run_summary.json` for counts and warnings.
* Encounter links establish visit responsibility. Events can have later timestamps than the visit, and individual prescribers and laboratory performers require separate evidence. See the [specialty audit](CARE_TEAMS.md#audit-specialty-assignments).
* Claim amounts use model units. Patient expenses and premiums can all be zero. Estimating household spending by condition requires local prices, benefit rules, payments and a method for allocating shared charges. Disability measures describe health loss separately.
* Some upstream models retain international practice patterns. Native document formats may differ from localized CSV labels. Validate FHIR resources against the intended receiving system.
