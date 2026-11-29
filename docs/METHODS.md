# Methods

## 1. Design principles

1. **Upstream untouched, every change declared.** The pinned Synthea release
   jar (`synthetichealth/synthea` commit `0857400`, 2026-11-25) is used as-is.
   Oman resources are prepended to the classpath, Oman modules are loaded
   with `-d`, and each change to an upstream module is either a declarative
   operation (`scale`, `thin`, `set`, `set_state`, `redirect`, `disable`;
   `omansynth/build/patching.py`) listed with its rationale and source in
   `config/epidemiology/module_tuning.yaml`, or a structural patch
   (`stock_patches.py`) whose parameters live in `cardiometabolic.yaml`.
2. **Parameters in YAML, logic in Python.** Prevalence curves, allele
   frequencies, detection probabilities and sources are configuration; the
   JSON state machines are generated from them, validated (every transition
   targets an existing state, probabilities in [0,1]) and written to `build/`.
3. **Targets first.** Each target in `config/targets.yaml` names its measure
   (recorded condition, true status, genotype, BMI), its source and an
   optional calibration key, so the same file drives validation and
   calibration.
4. **Evidence tiers.** A = Oman official statistic (NCSI, MOH, STEPS 2025,
   National Cancer Registry, all from the supplied documents); B = Oman
   peer-reviewed study; C = GCC/MENA estimate; D = modelling assumption.
   *Verification note:* live literature search was unavailable while this
   pipeline was built, so B/C values (and the author/year labels attached to
   them) come from domain knowledge of the published literature and should be
   checked before being cited.  All tier-A numbers were extracted directly
   from the supplied documents (`data/raw/`, page numbers given).

## 2. Population

* **Size & broad structure (A):** 3,039,349 Omanis mid-2025; <5 y 11.1%,
  <15 y 36.7%, 15-49 y 51.5%, 50-59 y 5.7%, 60+ 6.2% (MOH Health Facts 2025).
* **Five-year pyramid (A, derived):** the 2021 Omani population by 5-year age
  group and sex (NCSI denominators in the Cancer Registry 2021 report, Table
  1) is expanded to single years, aged to 2025 with survival from 2025 Omani
  deaths by age (MOH Births & Deaths Facts 2025), the 2022-2025 Omani
  live-birth cohorts are inserted (sex ratio at birth 31,467:30,447), and the
  result is raked to the 2025 broad shares and total
  (`omansynth/data_prep/population.py` -> `data/derived/`).
* **Geography:** 11 governorates (Omani shares from the 2021 NCSI table) and
  63 wilayats with centroids and postal codes; Synthea "state" = Oman,
  "city" = wilayat, "county" = governorate.
* **Nationality:** Synthea's race field is used only as a carrier
  (Omani = WHITE because Synthea overwrites the OTHER column; expatriates =
  ASIAN / BLACK / NATIVE).  Every Oman module branches on it; labels are
  rewritten to `RACE = arab/asian/black` and `ETHNICITY = omani/non_omani` in
  `patients.csv`.  `--scope total` mixes 56.7% Omani with an expatriate
  pyramid (D-shape, A-total).
* **Health system:** MOH hospitals (44) and one or two health centres per
  wilayat; MOH free care for citizens (payer "Ministry of Health Oman");
  Dhamani mandatory insurance for expatriates; Oman EPI schedule (coverage
  ~99%, MOH Health Facts 2025).
* **Names:** Omani given names; middle name = father's name; family/tribal names.

## 3. Cardiometabolic models (STEPS 2025, Omani nationals, n = 7,097)

* **Onset curves.** For hypertension, type 2 diabetes, prediabetes (IFG) and
  dyslipidaemia, the STEPS prevalence of *true* disease (measured or treated
  or previously diagnosed) in the 18-29 / 30-44 / 45-59 / 60+ bands is read as
  a cumulative-onset curve at band mid-points (24, 37, 52, 68 y) and
  extrapolated to 90 y.  The generator converts the curve into piecewise
  uniform onset-age bands (Delay states) per sex - matching age- and
  sex-specific prevalence by construction.  The upstream race-based lifetime
  risks and Gaussian onset ages are removed.
* **Undiagnosed phase.** After true onset (attribute set), diagnosis happens
  with probability `at_onset`, otherwise yearly with age-dependent detection
  probabilities (hypertension, dyslipidaemia, all generated modules) or at
  each wellness review (diabetes: a gate inserted in
  `metabolic_syndrome_care`).  Probabilities were set from the STEPS
  awareness cascade (e.g. hypertension awareness 4.3% at 18-29 rising to
  75.4% at 60+; diabetes 43.9% at 30-44, 83.7% at 60+) and checked against
  the STEPS *self-reported diagnosis* prevalence, which is the EHR-comparable
  figure.
* **BMI.** Synthea's uniform yearly adult weight gain gives a far too narrow
  distribution.  The common gain was lowered and each adult receives a
  sex-specific Gaussian relative weight change at 20 and 35 y (women's
  second change includes post-partum retention), applied once to the Weight
  vital sign via a CQL expression (`oman_body_weight`).  Calibrated to STEPS
  mean BMI, overweight and obesity by age band and sex.
* **Tobacco & alcohol.** Synthea hard-codes US smoking rates at 16 y and 2.5%
  alcohol dependence at 25 y; `oman_lifestyle` overrides them with Omani
  sex-specific rates (current smoking M 10.3% / F 0.2%; 99% lifetime alcohol
  abstainers) and the weekly quit probability is lowered.
* **CVD.** Upstream MI / IHD / stroke / AF events are driven by US risk
  equations; their monthly event probabilities are thinned with Bernoulli
  gates (`thin`) and the overall level calibrated to STEPS "ever had heart
  attack / angina / stroke".
* **CKD.** Nephropathy progression scaled so that coded CKD approaches
  GCC estimates.

## 4. Genetics and consanguinity

`oman_genetics` assigns at birth: parental relationship (first cousin 30.1%,
second/distant 16.6%, unrelated 53.3% - STEPS 2025), then HBB (A/S/beta-thal),
HBA (normal / alpha+ / alpha0) and G6PD (X-linked) genotypes using

    P(aa) = q^2 + F p q,     P(ab) = 2 q_a q_b (1 - F)

with F = 1/16 (first cousins), 1/64 (second cousins) or 0, plus a background
substructure term F = 0.01 (tribal/regional endogamy).  Mean F = 0.031.
Allele frequencies reproduce published Omani carrier rates (sickle-cell trait
~5.7%, SCD ~0.27%, beta-thal trait ~2.3%, alpha-thal deletion ~48% of
neonates, G6PD deficiency 25% of males).  Separate clinical modules handle
newborn screening (since 2006), premarital screening (uptake 65%) or
incidental detection for carriers, and diagnosis, care plans, medication,
transfusion programmes and crises for disease genotypes.  Expatriate groups
have their own frequencies and consanguinity.

## 5. Other conditions

* **Generated modules** (`chronic_conditions.yaml`): dyslipidaemia, MASLD,
  vitamin D deficiency, iron-deficiency anaemia (episodic, resolves after
  treatment), T1D, coeliac, PCOS, autism, Down syndrome - each with onset
  curve, undiagnosed model, work-up (LOINC labs, imaging studies), care plan,
  medication and follow-up.
* **Cancers** (`cancers.yaml`): age/sex-specific incidence = pooled 2020+2021
  Omani incident cases / 2 x 2021 population (Cancer Registry Tables 14-15,
  `scripts/extract_cancer_registry.py`).  Cumulative risk
  `1 - exp(-sum 5 x rate)` drives 13 generated cancer modules (with 5-year
  survival-based mortality), the upstream breast-cancer module (lifetime
  risk and onset-age bands; Omani women are diagnosed ~10 years younger), and
  the vendored prostate-cancer module.  Colorectal, lung and AML upstream
  modules are scaled (no national colonoscopy screening; lower incidence).
* **Vendored TIET-AI modules** (hepatitis B/C, cirrhosis, MDD, GAD, bipolar,
  GERD, glaucoma, IBD, migraine, MS, Parkinson's, psoriasis, prostate cancer,
  pneumonia): onset block replaced by Oman curves; HBV uses birth cohorts
  before/after 1990 (universal infant vaccination).
* **Upstream modules disabled** (no Oman counterpart): veteran modules, mTBI
  (veteran-only), homelessness, MEND programme, US AHC-HRSN and HARK
  questionnaires.  **Tuned:** substance-use screening, ADHD, epilepsy, RA,
  osteoporosis, gout, self-harm, opioids, firearm injuries, abortion (illegal
  in Oman), HIV, cystic fibrosis, residual anaemia, sexual activity (begins
  with marriage), asthma, dementia, hypothyroidism, CKD.

## 6. Ground truth

`java/oman-synthea-ext.jar` registers a Synthea `PatientExporter` writing
`csv/ground_truth_attributes.csv` (one row per patient: true disease status,
diagnosis flags, genotypes, parental consanguinity, smoking).  Post-processing
derives `ground_truth_conditions.csv` (patient x condition: TRUE_STATUS,
RECORDED_IN_EHR, FIRST_RECORDED, UNDIAGNOSED).

## 7. Calibration and validation

`python -m omansynth calibrate` runs the pipeline, compares each calibrated
indicator with its targets over all age-sex cells (n-weighted), and updates
the factor multiplicatively with damping 0.8.  Frozen factors and history are
in `config/calibration/`.  Every run writes `validation/validation_report.md`
(prevalence by age band and sex vs target, population pyramid, weighted mean
absolute error).  Multi-seed results: [VALIDATION.md](VALIDATION.md).

The simulation clock stops at the reference date: Synthea is called with
`-r <date>`, which anchors ages and the population structure, and with
`-e <date + 1 day>`, so no record is dated after the reference date.

**Independent check dashboard** (`omansynth/analysis/dashboard.py`). This is
separate from the target-driven validation. It recomputes demographics, adult
diagnosed prevalence (Wilson 95% CI, by sex and age band), measured risk
factors from the latest observations, true vs recorded prevalence,
immunisation coverage, utilisation and allergies. It uses only the CSV
output and the code lists in `analysis/disease_definitions.py`; nothing comes
from the configuration or `targets.yaml`. The output is a self-contained HTML
file plus JSON/CSV with the same numbers.

## 8. Known limitations

* Survey (STEPS) measures are compared with EHR-recorded conditions; the
  pipeline targets STEPS *self-reported diagnosis* for recorded conditions and
  STEPS *measured* prevalence for ground truth.
* Onset curves are cross-sectional (2025); cohort effects are only modelled
  for HBV.
* Comorbidity correlation is partly inherited from Synthea (diabetes ->
  hypertension -> CKD -> CVD); generated modules are independent of BMI.
* Expatriate parameters are approximations (tier C/D).
* Synthea's acute-care, medication and cost logic remains US-derived.
* Prevalence estimates at small populations (<2,000) are noisy for rare
  conditions; use larger runs or several seeds.
