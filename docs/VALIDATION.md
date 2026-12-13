# Historical multi-seed validation

These results were recorded in revision `903a0dc` before the current care module, population sampling and calibration factors. Use the validation output of a new run for the current model. See [methods](METHODS.md#7-calibration-and-validation).

Population 4000 living Omani patients per dataset; seeds [1, 2, 3]; reference date 2025-12-31.  Cells show mean (SD) across datasets vs target.

* Weighted mean absolute error per dataset (pp): [2.03, 2.25, 2.15]
* Mean absolute error over all cells (pp): 1.60; median 1.06

| indicator | sex | age | target % | simulated % mean (SD) | source |
|---|---|---|---:|---:|---|
| obesity | M | 18-29 | 17.10 | 15.89 (1.2) | A: Oman STEPS 2025 p.147 |
| obesity | F | 18-29 | 21.10 | 20.12 (2.1) | A: Oman STEPS 2025 p.147 |
| obesity | M | 30-44 | 29.70 | 26.19 (0.9) | A: Oman STEPS 2025 p.147 |
| obesity | F | 30-44 | 42.60 | 36.94 (3.3) | A: Oman STEPS 2025 p.147 |
| obesity | M | 45-59 | 33.40 | 32.55 (1.7) | A: Oman STEPS 2025 p.147 |
| obesity | F | 45-59 | 54.90 | 52.05 (4.5) | A: Oman STEPS 2025 p.147 |
| obesity | M | 60+ | 30.90 | 27.63 (5.5) | A: Oman STEPS 2025 p.147 |
| obesity | F | 60+ | 50.90 | 46.91 (3.7) | A: Oman STEPS 2025 p.147 |
| obesity | M | 18+ | 26.40 | 24.27 (1.1) | A: Oman STEPS 2025 p.147 |
| obesity | F | 18+ | 39.30 | 35.22 (1.1) | A: Oman STEPS 2025 p.147 |
| overweight_or_obese | M | 18-29 | 39.80 | 46.70 (2.4) | A: Oman STEPS 2025 p.146 |
| overweight_or_obese | F | 18-29 | 43.90 | 46.21 (1.1) | A: Oman STEPS 2025 p.146 |
| overweight_or_obese | M | 30-44 | 70.30 | 67.67 (1.1) | A: Oman STEPS 2025 p.146 |
| overweight_or_obese | F | 30-44 | 73.80 | 71.75 (3.6) | A: Oman STEPS 2025 p.146 |
| overweight_or_obese | M | 45-59 | 78.30 | 82.24 (1.1) | A: Oman STEPS 2025 p.146 |
| overweight_or_obese | F | 45-59 | 88.40 | 85.68 (2.1) | A: Oman STEPS 2025 p.146 |
| overweight_or_obese | M | 60+ | 71.40 | 73.99 (1.1) | A: Oman STEPS 2025 p.146 |
| overweight_or_obese | F | 60+ | 77.60 | 82.89 (0.7) | A: Oman STEPS 2025 p.146 |
| overweight_or_obese | M | 18+ | 62.00 | 64.36 (0.9) | A: Oman STEPS 2025 p.146 |
| overweight_or_obese | F | 18+ | 67.70 | 67.12 (1.4) | A: Oman STEPS 2025 p.146 |
| hypertension_total | M | 18-29 | 16.80 | 14.98 (2.1) | A: Oman STEPS 2025 p.140 |
| hypertension_total | F | 18-29 | 6.70 | 6.21 (0.3) | A: Oman STEPS 2025 p.140 |
| hypertension_total | M | 30-44 | 28.80 | 27.16 (0.7) | A: Oman STEPS 2025 p.140 |
| hypertension_total | F | 30-44 | 21.70 | 22.63 (2.9) | A: Oman STEPS 2025 p.140 |
| hypertension_total | M | 45-59 | 50.30 | 49.35 (2.3) | A: Oman STEPS 2025 p.140 |
| hypertension_total | F | 45-59 | 45.10 | 45.95 (2.0) | A: Oman STEPS 2025 p.140 |
| hypertension_total | M | 60+ | 71.10 | 68.48 (8.3) | A: Oman STEPS 2025 p.140 |
| hypertension_total | F | 60+ | 74.00 | 72.23 (4.8) | A: Oman STEPS 2025 p.140 |
| hypertension_total | M | 18+ | 32.90 | 31.99 (1.2) | A: Oman STEPS 2025 p.140 |
| hypertension_total | F | 18+ | 27.40 | 26.63 (1.1) | A: Oman STEPS 2025 p.140 |
| hypertension_diagnosed | M | 18-29 | 2.60 | 2.01 (0.5) | A: Oman STEPS 2025 p.92 |
| hypertension_diagnosed | F | 18-29 | 1.80 | 0.55 (0.5) | A: Oman STEPS 2025 p.92 |
| hypertension_diagnosed | M | 30-44 | 7.50 | 8.31 (1.6) | A: Oman STEPS 2025 p.92 |
| hypertension_diagnosed | F | 30-44 | 5.60 | 7.04 (1.6) | A: Oman STEPS 2025 p.92 |
| hypertension_diagnosed | M | 45-59 | 24.10 | 24.37 (2.2) | A: Oman STEPS 2025 p.92 |
| hypertension_diagnosed | F | 45-59 | 24.40 | 24.68 (3.1) | A: Oman STEPS 2025 p.92 |
| hypertension_diagnosed | M | 60+ | 50.00 | 53.86 (6.3) | A: Oman STEPS 2025 p.92 |
| hypertension_diagnosed | F | 60+ | 59.50 | 60.33 (3.1) | A: Oman STEPS 2025 p.92 |
| hypertension_diagnosed | M | 18+ | 13.00 | 14.34 (0.4) | A: Oman STEPS 2025 p.92 |
| hypertension_diagnosed | F | 18+ | 14.10 | 13.57 (0.5) | A: Oman STEPS 2025 p.92 |
| diabetes_total | M | 18-29 | 3.40 | 3.50 (0.4) | A: Oman STEPS 2025 p.152 |
| diabetes_total | F | 18-29 | 2.80 | 3.17 (1.3) | A: Oman STEPS 2025 p.152 |
| diabetes_total | M | 30-44 | 7.00 | 9.86 (1.0) | A: Oman STEPS 2025 p.152 |
| diabetes_total | F | 30-44 | 9.80 | 11.35 (1.8) | A: Oman STEPS 2025 p.152 |
| diabetes_total | M | 45-59 | 24.80 | 20.86 (1.3) | A: Oman STEPS 2025 p.152 |
| diabetes_total | F | 45-59 | 28.10 | 25.98 (5.3) | A: Oman STEPS 2025 p.152 |
| diabetes_total | M | 60+ | 40.70 | 41.24 (2.1) | A: Oman STEPS 2025 p.152 |
| diabetes_total | F | 60+ | 47.80 | 49.03 (1.4) | A: Oman STEPS 2025 p.152 |
| diabetes_total | M | 18+ | 12.30 | 13.38 (1.1) | A: Oman STEPS 2025 p.152 |
| diabetes_total | F | 18+ | 15.40 | 15.17 (0.4) | A: Oman STEPS 2025 p.152 |
| diabetes_diagnosed | M | 18-29 | 0.00 | 0.96 (0.1) | A: Oman STEPS 2025 p.97 |
| diabetes_diagnosed | F | 18-29 | 0.50 | 0.35 (0.3) | A: Oman STEPS 2025 p.97 |
| diabetes_diagnosed | M | 30-44 | 2.00 | 5.42 (1.2) | A: Oman STEPS 2025 p.97 |
| diabetes_diagnosed | F | 30-44 | 6.30 | 6.56 (1.4) | A: Oman STEPS 2025 p.97 |
| diabetes_diagnosed | M | 45-59 | 18.00 | 16.46 (0.3) | A: Oman STEPS 2025 p.97 |
| diabetes_diagnosed | F | 45-59 | 20.00 | 19.00 (4.1) | A: Oman STEPS 2025 p.97 |
| diabetes_diagnosed | M | 60+ | 36.30 | 39.74 (1.4) | A: Oman STEPS 2025 p.97 |
| diabetes_diagnosed | F | 60+ | 38.70 | 41.25 (3.5) | A: Oman STEPS 2025 p.97 |
| diabetes_diagnosed | M | 18+ | 7.60 | 9.89 (1.0) | A: Oman STEPS 2025 p.97 |
| diabetes_diagnosed | F | 18+ | 10.70 | 10.34 (0.5) | A: Oman STEPS 2025 p.97 |
| dyslipidemia_total | M | 18-29 | 11.20 | 12.75 (0.9) | A: Oman STEPS 2025 p.159 |
| dyslipidemia_total | F | 18-29 | 17.70 | 18.84 (1.3) | A: Oman STEPS 2025 p.159 |
| dyslipidemia_total | M | 30-44 | 28.90 | 29.01 (1.4) | A: Oman STEPS 2025 p.159 |
| dyslipidemia_total | F | 30-44 | 39.20 | 42.31 (1.3) | A: Oman STEPS 2025 p.159 |
| dyslipidemia_total | M | 45-59 | 48.90 | 46.28 (4.5) | A: Oman STEPS 2025 p.159 |
| dyslipidemia_total | F | 45-59 | 60.10 | 59.50 (1.6) | A: Oman STEPS 2025 p.159 |
| dyslipidemia_total | M | 60+ | 53.60 | 52.96 (4.6) | A: Oman STEPS 2025 p.159 |
| dyslipidemia_total | F | 60+ | 79.40 | 82.03 (1.6) | A: Oman STEPS 2025 p.159 |
| dyslipidemia_total | M | 18+ | 29.50 | 29.68 (0.6) | A: Oman STEPS 2025 p.159 |
| dyslipidemia_total | F | 18+ | 41.40 | 41.83 (0.8) | A: Oman STEPS 2025 p.159 |
| dyslipidemia_diagnosed | M | 18-29 | 0.70 | 0.99 (0.4) | A: Oman STEPS 2025 p.103 |
| dyslipidemia_diagnosed | F | 18-29 | 1.10 | 0.87 (0.3) | A: Oman STEPS 2025 p.103 |
| dyslipidemia_diagnosed | M | 30-44 | 9.80 | 7.39 (1.8) | A: Oman STEPS 2025 p.103 |
| dyslipidemia_diagnosed | F | 30-44 | 7.20 | 8.23 (0.8) | A: Oman STEPS 2025 p.103 |
| dyslipidemia_diagnosed | M | 45-59 | 28.10 | 27.47 (2.9) | A: Oman STEPS 2025 p.103 |
| dyslipidemia_diagnosed | F | 45-59 | 28.50 | 26.75 (5.2) | A: Oman STEPS 2025 p.103 |
| dyslipidemia_diagnosed | M | 60+ | 40.40 | 46.23 (3.8) | A: Oman STEPS 2025 p.103 |
| dyslipidemia_diagnosed | F | 60+ | 55.50 | 58.97 (1.5) | A: Oman STEPS 2025 p.103 |
| dyslipidemia_diagnosed | M | 18+ | 13.10 | 13.41 (1.1) | A: Oman STEPS 2025 p.103 |
| dyslipidemia_diagnosed | F | 18+ | 14.70 | 14.36 (0.9) | A: Oman STEPS 2025 p.103 |
| cvd_history | M | 18-29 | 0.10 | 0.00 (0.0) | A: Oman STEPS 2025 p.107 |
| cvd_history | F | 18-29 | 0.90 | 0.00 (0.0) | A: Oman STEPS 2025 p.107 |
| cvd_history | M | 30-44 | 1.60 | 0.22 (0.0) | A: Oman STEPS 2025 p.107 |
| cvd_history | F | 30-44 | 0.60 | 0.23 (0.4) | A: Oman STEPS 2025 p.107 |
| cvd_history | M | 45-59 | 4.50 | 2.23 (1.1) | A: Oman STEPS 2025 p.107 |
| cvd_history | F | 45-59 | 3.00 | 1.91 (0.8) | A: Oman STEPS 2025 p.107 |
| cvd_history | M | 60+ | 10.80 | 20.88 (2.3) | A: Oman STEPS 2025 p.107 |
| cvd_history | F | 60+ | 9.30 | 12.76 (5.0) | A: Oman STEPS 2025 p.107 |
| cvd_history | M | 18+ | 2.50 | 2.81 (0.5) | A: Oman STEPS 2025 p.107 |
| cvd_history | F | 18+ | 2.20 | 1.74 (0.5) | A: Oman STEPS 2025 p.107 |
| chronic_respiratory_disease | M | 18-29 | 3.60 | 3.99 (0.9) | A: Oman STEPS 2025 p.112 |
| chronic_respiratory_disease | F | 18-29 | 4.20 | 3.83 (1.2) | A: Oman STEPS 2025 p.112 |
| chronic_respiratory_disease | M | 30-44 | 3.00 | 4.90 (0.9) | A: Oman STEPS 2025 p.112 |
| chronic_respiratory_disease | F | 30-44 | 3.10 | 3.08 (0.6) | A: Oman STEPS 2025 p.112 |
| chronic_respiratory_disease | M | 45-59 | 2.30 | 4.38 (2.2) | A: Oman STEPS 2025 p.112 |
| chronic_respiratory_disease | F | 45-59 | 5.00 | 2.54 (0.5) | A: Oman STEPS 2025 p.112 |
| chronic_respiratory_disease | M | 60+ | 6.30 | 6.08 (0.9) | A: Oman STEPS 2025 p.112 |
| chronic_respiratory_disease | F | 60+ | 8.30 | 3.13 (0.4) | A: Oman STEPS 2025 p.112 |
| chronic_respiratory_disease | M | 18+ | 3.40 | 4.66 (0.5) | A: Oman STEPS 2025 p.112 |
| chronic_respiratory_disease | F | 18+ | 4.40 | 3.22 (0.4) | A: Oman STEPS 2025 p.112 |
| ckd_coded_adults | T | adults | 8.00 | 7.90 (0.3) | C: GBD 2021 Oman all-stage CKD ~9% of adults (approximate); MOH 2,842 on dialysis (A) |
| current_smoking | M | 18+ | 10.30 | 10.27 (1.1) | A: Oman STEPS 2025 p.factsheet |
| current_smoking | F | 18+ | 0.20 | 0.17 (0.0) | A: Oman STEPS 2025 p.factsheet |
| sickle_cell_trait_true | T | all_ages | 5.70 | 5.61 (0.3) | B: Al-Riyami & Ebrahim 2003; Alkindi 2010 (4.8-6.0%) |
| sickle_cell_disease | T | all_ages | 0.25 | 0.17 (0.0) | B: 0.2-0.3% (Al Zeedi & Al Abri 2021) |
| beta_thal_trait_true | T | all_ages | 2.30 | 2.37 (0.2) | B: 2.0-2.6% |
| g6pd_deficiency_male | M | all_ages_M | 25.00 | 26.04 (0.4) | B: ~25-27% of Omani males |
| consanguinity_parents | T | all_ages | 47.00 | 46.29 (0.5) | A: STEPS 2025 (47.0% related to spouse) |
| masld_true_adults | T | adults | 32.00 | 30.64 (0.9) | C: MENA NAFLD 32-36% (Younossi) |
| hepatitis_b_true_adults | T | adults | 1.40 | 1.36 (0.2) | B: cohort-weighted HBsAg (pre-1990 cohorts 2-3%, vaccinated <0.3%) |
| iron_deficiency_anemia_female_15_49 | F | F_15_49 | 30.00 | 29.44 (1.0) | A: Oman National Nutrition Survey 2017 (anaemia WRA ~28-30%); ever-diagnosed |
| asthma_children_6_14 | T | children_6_14 | 6.50 | 3.51 (0.3) | B: Oman ISAAC (Al-Riyami 2003): current wheeze 6-7y 10.5%, physician-diagnosed asthma ~6-7% |
| type1_diabetes_under20 | T | under_20 | 0.12 | 0.11 (0.1) | B/C: Oman T1D incidence 2.5-7/100k; IDF MENA |
| multiple_sclerosis | T | all_ages | 0.03 | 0.01 (0.0) | B: Oman MS 26-38 per 100,000 |
| depression_diagnosed_adults | T | adults | 1.50 | 1.62 (0.3) | A/D: STEPS 2025 episode 7.1% with ~10% treated -> ~1-2% coded |
| breast_cancer_women_30plus | F | F_30plus | 0.90 | 0.95 (0.3) | A: Oman NCR cumulative incidence x survival (derived) |

## Population pyramid (% of total, mean across datasets)

| age | target M | sim M | target F | sim F |
|---|---:|---:|---:|---:|
| 0-4 | 5.64 | 5.56 | 5.45 | 5.44 |
| 5-9 | 6.69 | 6.87 | 6.45 | 6.20 |
| 10-14 | 6.33 | 5.92 | 6.10 | 5.92 |
| 15-19 | 4.71 | 4.73 | 4.56 | 5.12 |
| 20-24 | 3.75 | 3.60 | 3.63 | 3.64 |
| 25-29 | 3.67 | 3.99 | 3.56 | 3.58 |
| 30-34 | 3.99 | 4.00 | 3.87 | 4.04 |
| 35-39 | 3.90 | 3.80 | 3.82 | 3.55 |
| 40-44 | 3.45 | 3.48 | 3.39 | 3.54 |
| 45-49 | 2.58 | 2.62 | 2.57 | 2.39 |
| 50-54 | 1.71 | 1.73 | 1.67 | 1.74 |
| 55-59 | 1.15 | 1.23 | 1.16 | 1.11 |
| 60-64 | 0.96 | 1.03 | 1.03 | 0.93 |
| 65-69 | 0.72 | 0.78 | 0.86 | 0.88 |
| 70-74 | 0.48 | 0.69 | 0.60 | 0.51 |
| 75-79 | 0.35 | 0.34 | 0.41 | 0.35 |
| 80-84 | 0.21 | 0.29 | 0.24 | 0.12 |
| 85+ | 0.17 | 0.16 | 0.19 | 0.14 |
