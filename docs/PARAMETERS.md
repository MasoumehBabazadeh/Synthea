# Parameter catalogue

Selected settings from [the configuration](../config/). Evidence labels identify **A** Oman official statistic (NCSI / MOH / STEPS 2025 / Cancer Registry), **B** Oman peer-reviewed study, **C** GCC/MENA estimate, **D** modelling assumption.

Onset curves use `age:cumulative-%` before calibration. See [methods](METHODS.md) for interpretation.

## Cardiometabolic (patched upstream modules)

### hypertension
* module: `hypertension.json`
* male onset: 18:0.00% / 24:20.00% / 37:26.50% / 52:50.30% / 68:80.00% / 90:88.00%
* female onset: 18:0.00% / 24:6.70% / 37:21.70% / 52:45.10% / 68:80.00% / 90:88.00%
* diagnosis model: `{'at_onset': 0.05, 'annual': {'<30': 0.04, '<40': 0.05, '<50': 0.08, '<60': 0.11, '>=60': 0.16}, 'annual_male': {'<30': 0.03, '<40': 0.03, '<50': 0.065, '<60': 0.1, '>=60': 0.14}}`

### type2_diabetes
* module: `metabolic_syndrome_disease.json`
* male onset: 18:0.00% / 24:3.40% / 37:7.00% / 52:24.80% / 68:42.00% / 90:50.00%
* female onset: 18:0.00% / 24:2.80% / 37:9.80% / 52:28.10% / 68:52.00% / 90:60.00%
* diagnosis model: `{'per_review': {'<30': 0.06, '<40': 0.15, '<50': 0.25, '>=50': 0.35}, 'per_review_female': {'<30': 0.06, '<40': 0.15, '<50': 0.18, '>=50': 0.22}, 'prediabetes_per_review': {'>=18': 0.1}}`

### Cardiovascular risk multipliers (thinning of US risk-equation events)

| module | multiplier |
|---|---:|
| myocardial_infarction | 0.15 |
| stable_ischemic_heart_disease | 0.05 |
| stroke | 0.6 |
| atrial_fibrillation | 0.6 |

### Tobacco / alcohol
`{'start_probability_at_16': {'male': 0.2, 'female': 0.004}, 'quit_probability_per_week': 0.0005, 'alcohol_dependence_probability': 0.002}`

## Anthropometry

* Synthea lifecycle: `{'adult_weight_gain': [0.25, 0.85], 'adult_max_weight_age': 50, 'geriatric_weight_loss_age': 65, 'geriatric_weight_loss': [0.2, 0.6]}`
* weight shocks: `{'age_20': {'male': {'mean': 0.04, 'sd': 0.2}, 'female': {'mean': 0.1, 'sd': 0.24}}, 'age_35': {'male': {'mean': 0.04, 'sd': 0.12}, 'female': {'mean': 0.16, 'sd': 0.21}}}`

## Genetics (consanguinity-adjusted)

| population | first cousin | second/distant | none | F background |
|---|---:|---:|---:|---:|
| omani | 0.301 | 0.166 | 0.533 | 0.01 |
| south_asian | 0.1 | 0.05 | 0.85 | 0.005 |
| african | 0.05 | 0.05 | 0.9 | 0.002 |
| arab_other | 0.2 | 0.1 | 0.7 | 0.005 |

| population | HbS | beta-thal | alpha+ | alpha0 | G6PD def. |
|---|---:|---:|---:|---:|---:|
| omani | 0.031 | 0.0125 | 0.28 | 0.002 | 0.25 |
| south_asian | 0.004 | 0.02 | 0.15 | 0.002 | 0.05 |
| african | 0.06 | 0.005 | 0.2 | 0.001 | 0.15 |
| arab_other | 0.01 | 0.02 | 0.1 | 0.003 | 0.05 |

Expected Omani genotype prevalence (analytic): SS 0.19%, SB 0.08%, AS 5.74%, AB 2.32%, BB 0.05%, alpha_trait 8.75%, HbH 0.11%, g6pd_m 25.00%, g6pd_f 6.84%

## Generated chronic-condition modules

| module | condition (SNOMED) | male onset | female onset | diagnosis | sources |
|---|---|---|---|---|---|
| oman_dyslipidemia | Hyperlipidemia (disorder) (55822004) | 15:0.00% / 24:11.20% / 37:28.90% / 52:48.90% / 68:53.60% / 90:56.00% | 15:0.00% / 24:17.70% / 37:39.20% / 52:60.10% / 68:79.40% / 90:82.00% | `{'at_onset': 0.02, 'annual': {'<30': 0.01, '<40': 0.04, '<50': 0.07, '>=50': 0.1}, 'annual_female': {'<30': 0.01, '<40': 0.018, '<50': 0.055, '>=50': 0.07}}` | A: Oman STEPS 2025 Omani databook p.159 (TC>=5.0 mmol/L or meds or previously diagnosed)<br>A: STEPS 2025 p.103 (ever told raised cholesterol) -> diagnosed fraction<br>A: STEPS 2025 p.105 (60.3% of diagnosed on medication) |
| oman_masld | Steatosis of liver (disorder) (197321007) | 10:0.00% / 24:14.00% / 37:30.00% / 52:40.00% / 68:42.00% / 90:42.00% | 10:0.00% / 24:10.00% / 37:25.00% / 52:38.00% / 68:42.00% / 90:42.00% | `{'at_onset': 0.03, 'annual': {'<40': 0.012, '>=40': 0.025}}` | C: Younossi et al. Hepatology 2016/2023 global meta-analysis - MENA NAFLD prevalence 32-36%<br>C: GCC hospital/primary-care ultrasound studies (Saudi Arabia, UAE, Oman) 25-45% of adults<br>D: diagnosed fraction ~25% (mostly incidental abdominal ultrasound) |
| oman_vitamin_d_deficiency | Vitamin D deficiency (disorder) (34713006) | 1:0.00% / 10:25.00% / 20:40.00% / 35:50.00% / 60:55.00% / 90:55.00% | 1:0.00% / 10:30.00% / 20:55.00% / 35:70.00% / 60:75.00% / 90:75.00% | `{'at_onset': 0.01, 'annual': {'<15': 0.005, '<40': 0.02, '>=40': 0.03}}` | B: Abiaka et al. 2013; Al-Kindi 2011 (Oman): 25(OH)D <50 nmol/L in 60-90% of Omani women and children<br>C: GCC systematic reviews (Bassil 2013; Chakhtoura 2018) - very high deficiency prevalence<br>D: coded diagnosis only after testing (~20-30% of deficient adults ever coded) |
| oman_iron_deficiency_anemia | Iron deficiency anemia (disorder) (87522002) | 0.5:0.00% / 5:10.00% / 12:13.00% / 18:15.00% / 30:16.00% / 45:17.00% / 60:20.00% / 90:26.00% | 0.5:0.00% / 5:10.00% / 12:14.00% / 18:24.00% / 30:36.00% / 45:44.00% / 60:47.00% / 90:52.00% | `{'at_onset': 0.55, 'annual': {'>=0': 0.15}}` | A: Oman National Nutrition Survey 2017 (MOH/UNICEF): anaemia in women 15-49 ~28-30%, children 6-59 m ~25%<br>A: MOH Health Facts 2025 - anaemia 37 per 10,000 hospital discharges; blood diseases 7% of admissions<br>D: ~60% of anaemia iron-deficient; episodic with treatment resolution |
| oman_type1_diabetes | Diabetes mellitus type 1 (disorder) (46635009) | 1:0.00% / 5:0.03% / 10:0.08% / 15:0.13% / 20:0.16% / 40:0.22% | 1:0.00% / 5:0.03% / 10:0.08% / 15:0.13% / 20:0.16% / 40:0.21% | `{'at_onset': 1.0}` | B: Al-Yaarubi et al. 2014; Soliman 1996 - Oman T1D incidence 2.5-7/100,000 children <15y (rising)<br>C: IDF Atlas 2025 MENA - T1D prevalence ~0.1-0.2% under 20 |
| oman_celiac_disease | Celiac disease (disorder) (396331005) | 1:0.00% / 10:0.06% / 25:0.11% / 50:0.15% / 90:0.17% | 1:0.00% / 10:0.10% / 25:0.20% / 50:0.27% / 90:0.30% | `{'at_onset': 0.3, 'annual': {'>=0': 0.05}}` | C: MENA seroprevalence ~1% (Barada 2010; Al-Hussaini 2017 Saudi children 1.5%); diagnosed fraction ~15% |
| oman_pcos | Polycystic ovaries (disorder) (69878008) | 14:0.00% / 20:0.00% / 30:0.00% / 40:0.00% | 14:0.00% / 20:7.00% / 30:11.00% / 40:12.00% | `{'at_onset': 0.1, 'annual': {'<45': 0.07}}` | C: GCC/MENA PCOS prevalence 8-16% of reproductive-age women (Rotterdam); Oman hospital data (Al-Busaidi)<br>D: diagnosed ~45% (infertility / menstrual work-up) |
| oman_autism | Autistic disorder (disorder) (408856003) | 1:0.00% / 3:0.40% / 6:0.60% | 1:0.00% / 3:0.10% / 6:0.15% | `{'at_onset': 0.3, 'annual': {'<12': 0.25}}` | B: Al-Farsi et al. 2011 (Oman national registry 1.4/10,000 - under-ascertained); Al-Mamri 2019 Oman 0.2%<br>C: GCC school-based studies 0.3-1% |
| oman_down_syndrome | Complete trisomy 21 syndrome (disorder) (41040004) | 0:0.00% / 0.01:0.22% | 0:0.00% / 0.01:0.20% | `{'at_onset': 1.0}` | B: Oman birth-defects data - Down syndrome ~2.0-2.5 per 1,000 live births (high maternal age, high parity) |

## Vendored TIET-AI modules - Oman onset

| module | male onset | female onset | diagnosis | sources |
|---|---|---|---|---|
| major_depressive_disorder | 12:0.00% / 18:2.00% / 30:5.50% / 45:8.00% / 60:9.50% / 85:10.00% | 12:0.00% / 18:3.00% / 30:8.00% / 45:11.50% / 60:13.50% / 85:14.50% | `{'at_onset': 0.04, 'annual': {'>=12': 0.012}}` | A: STEPS 2025 Omani - depressive episode in last 12 months 7.1% (M 5.9%, F 8.2%); only 10.1% received antidepressants, 9.4% counselling<br>D: lifetime curve chosen so that 12-month episode prevalence ~7%; coded diagnosis limited to help-seekers |
| generalized_anxiety_disorder | 12:0.00% / 25:1.50% / 40:3.00% / 55:4.00% / 70:4.50% | 12:0.00% / 25:2.50% / 40:5.00% / 55:6.50% / 70:7.00% | `{'at_onset': 0.1, 'annual': {'>=12': 0.02}}` | C: GCC/MENA community surveys - GAD 12-month 2-5%; low help-seeking (Al-Sinawi 2012 Oman primary care) |
| bipolar_disorder | 15:0.00% / 25:0.35% / 35:0.55% / 50:0.65% | 15:0.00% / 25:0.35% / 35:0.55% / 50:0.65% | `{'at_onset': 0.5, 'annual': {'>=15': 0.15}}` | C: WMH surveys MENA - lifetime bipolar I/II ~0.6-1.0% |
| hepatitis_b | 0:0.00% / 10:0.20% / 40:0.25% | 0:0.00% / 10:0.15% / 40:0.20% | `{'at_onset': 0.0, 'annual': {'<15': 0.005, '<45': 0.05, '>=45': 0.04}}` | B: Oman HBsAg carriage 2-7% before universal infant HBV vaccination (introduced 1990); <0.5% in vaccinated cohorts<br>A: MOH Health Facts 2025 - HepB3 coverage 99.7%; blood-donor anti-HBc positivity 0.12% |
| hepatitis_c | 15:0.00% / 30:0.20% / 45:0.50% / 60:0.60% | 15:0.00% / 30:0.15% / 45:0.35% / 60:0.40% | `{'at_onset': 0.05, 'annual': {'>=15': 0.06}}` | C: EMRO excluding Egypt/Pakistan - anti-HCV 0.3-1%; Oman blood donors ~0.4% (B) |
| cirrhosis | 35:0.00% / 50:0.12% / 65:0.35% / 85:0.60% | 35:0.00% / 50:0.08% / 65:0.25% / 85:0.45% | `{'at_onset': 0.6, 'annual': {'>=35': 0.25}}` | C: GBD 2021 Oman - cirrhosis & chronic liver disease prevalence ~0.15-0.25% (MASLD/HBV dominant aetiology) |
| multiple_sclerosis | 15:0.00% / 25:0.01% / 35:0.02% / 45:0.03% / 60:0.03% | 15:0.00% / 25:0.02% / 35:0.05% / 45:0.06% / 60:0.07% | `{'at_onset': 0.5, 'annual': {'>=15': 0.4}}` | B: Oman MS prevalence 26-38 per 100,000 (Al-Asmi et al. 2016-2022), F:M ~2:1, onset 20-40 |
| inflammatory_bowel_disease | 10:0.00% / 20:0.01% / 30:0.03% / 45:0.04% / 65:0.06% | 10:0.00% / 20:0.01% / 30:0.03% / 45:0.04% / 65:0.05% | `{'at_onset': 0.4, 'annual': {'>=10': 0.35}}` | B/C: Oman & GCC IBD prevalence ~30-60 per 100,000, rising (Al-Shamsi 2019; Mosli 2021) |
| psoriasis | 10:0.00% / 30:0.60% / 45:1.00% / 60:1.30% / 75:1.50% | 10:0.00% / 30:0.50% / 45:0.90% / 60:1.20% / 75:1.40% | `{'at_onset': 0.4, 'annual': {'>=10': 0.12}}` | C: GCC dermatology surveys - psoriasis 0.8-1.8% (Saudi Arabia, UAE) |
| gerd | 15:0.00% / 30:7.00% / 45:14.00% / 60:19.00% / 80:21.00% | 15:0.00% / 30:8.00% / 45:16.00% / 60:21.00% / 80:23.00% | `{'at_onset': 0.12, 'annual': {'>=15': 0.03}}` | C: GCC GERD symptom prevalence 20-30% (Saudi, UAE); coded GERD ~30-40% of symptomatic |
| glaucoma | 40:0.00% / 55:1.50% / 70:4.50% / 85:8.00% | 40:0.00% / 55:1.30% / 70:4.00% / 85:7.50% | `{'at_onset': 0.05, 'annual': {'>=40': 0.07}}` | B: Oman National Glaucoma Survey (Khandekar et al. 2008) - glaucoma 4.75% of adults 30+, ~50% undiagnosed |
| migraine | 10:0.00% / 20:2.50% / 30:4.00% / 40:5.00% / 50:5.50% | 10:0.00% / 20:6.00% / 30:10.00% / 40:12.00% / 50:13.00% | `{'at_onset': 0.2, 'annual': {'>=10': 0.05}}` | C: Global Burden of Disease / MENA - migraine F 12-15%, M 5-7%; diagnosed ~40% |
| parkinsons_disease | 50:0.00% / 60:0.20% / 70:0.60% / 80:1.30% / 90:2.20% | 50:0.00% / 60:0.15% / 70:0.45% / 80:1.00% / 90:1.70% | `{'at_onset': 0.6, 'annual': {'>=50': 0.3}}` | C: GBD 2021 MENA - Parkinson's prevalence ~0.5-1% of 60+ |
| prostate_cancer | registry: Prostate | | | |
| pneumonia | upstream onset kept | | | |

## Cancers (Oman National Cancer Registry 2020-2021)

| module | registry sites | SNOMED | 5-y survival |
|---|---|---|---:|
| oman_thyroid_cancer | Thyroid | 363478007 | 0.97 |
| oman_lymphoma_nhl | Non-Hodgkin lymphoma | 118601006 | 0.65 |
| oman_hodgkin_lymphoma | Hodgkin disease | 118599009 | 0.85 |
| oman_lymphoid_leukaemia | Lymphoid leukaemia | 91857003 | 0.75 |
| oman_brain_cancer | Brain, nervous system | 428061005 | 0.35 |
| oman_stomach_cancer | Stomach | 363349007 | 0.3 |
| oman_liver_cancer | Liver | 93870000 | 0.15 |
| oman_ovarian_cancer | Ovary | 363443007 | 0.45 |
| oman_cervical_cancer | Cervix uteri | 363354003 | 0.65 |
| oman_kidney_cancer | Kidney | 363518003 | 0.7 |
| oman_bladder_cancer | Bladder | 399326009 | 0.7 |
| oman_pancreatic_cancer | Pancreas | 363418001 | 0.1 |
| oman_multiple_myeloma | Multiple myeloma | 109989006 | 0.5 |
| breast_cancer (upstream) | Breast | 254837009 | upstream |

See the [module inventory](MODULES.md) for tuning and exclusions.

## Calibration factors

_utilisation fit on 20 cohorts of 2,000 (seeds 401-420), damping 0.8; end_stage_kidney and addiction pooled over the rounds (docs/UTILISATION.md)_

| key | factor |
|---|---:|
| addiction | 0.0107 |
| asthma | 0.5148 |
| birth_spacing | 0.055 |
| birth_spacing_review | 2.8082 |
| cardiovascular | 1.5737 |
| ckd | 2.4344 |
| dental_visits | 0.3891 |
| end_stage_kidney | 0.137 |
| fertility_15 | 6.2613 |
| fertility_20 | 0.3993 |
| fertility_25 | 0.2383 |
| fertility_30 | 0.1645 |
| fertility_35 | 0.1419 |
| fertility_40 | 0.1102 |
| fertility_45 | 0.0012 |
| followup_dermatology | 2.5973 |
| followup_ent | 1.9595 |
| followup_general_medicine | 5.4223 |
| followup_general_surgery | 2.7833 |
| followup_obgyn | 3.0 |
| followup_ophthalmology | 1.888 |
| followup_orthopaedics | 2.1088 |
| followup_psychiatry | 3.0 |
| followup_urology | 3.0 |
| hypertension | 0.849 |
| injuries | 0.3383 |
| lower_respiratory | 0.5307 |
| oman_dyslipidemia | 1.0637 |
| oman_iron_deficiency_anemia | 0.8595 |
| oman_masld | 1.2318 |
| otitis_media | 0.5958 |
| outpatient_emergency | 1.4559 |
| outpatient_morbidity | 1.0 |
| outpatient_non_curative | 0.0602 |
| pathway_cardiology | 0.02 |
| pathway_dermatology | 0.9614 |
| pathway_diabetes_endocrine | 0.3005 |
| pathway_gastroenterology | 0.0343 |
| pathway_general_medicine | 1.0 |
| pathway_nephrology | 0.02 |
| pathway_neurology | 0.7159 |
| pathway_obgyn | 1.0 |
| pathway_oncology | 0.036 |
| pathway_ophthalmology | 0.0237 |
| pathway_orthopaedics | 1.0 |
| pathway_psychiatry | 1.0 |
| referral_dermatology | 2.1078 |
| referral_ent | 2.0251 |
| referral_general_medicine | 2.6389 |
| referral_general_surgery | 1.6983 |
| referral_obgyn | 3.5 |
| referral_ophthalmology | 3.5 |
| referral_orthopaedics | 3.5 |
| referral_psychiatry | 1.0 |
| referral_urology | 1.5657 |
| type2_diabetes | 0.9086 |
