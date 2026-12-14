# Data sources

## Official statistics and reports

The repository includes selected extracts and translations. The original reports are external sources. Paths in the last column are relative to [data/raw](../data/raw/) unless linked elsewhere.

| Document | Publisher / date | Used for | Extract or reference |
|---|---|---|---|
| Annual Health Report 2025 | Oman MOH | Workforce ratios, outpatient visit benchmarks and hospital clinic eligibility, tables 4-6, 7-8, 7-17 and 7-18 | [Care model and page references](CARE_TEAMS.md#clinical-responsibility-and-hospital-selection) |
| Annual Health Report 2024 | Oman MOH | Earlier comparison values for workforce and annual outpatient visits | [Historical care study](CARE_CALIBRATION.md) |
| Nutrition-related knowledge, attitudes and practices survey 2023 | Oman MOH | Household income and education bands for Omani respondents aged 19–60, table 11 | [Survey and assumptions](OMAN_LOCALIZATION.md#population-care-and-social-conditions) |
| Oman STEPS 2025 Data Book - Omani (167 p.) | MOH / WHO, survey Apr-Oct 2025, book 18-05-2026 | all cardiometabolic, tobacco, consanguinity targets (age x sex) | `steps2025_omani_indicators.csv` (page numbers per row) |
| Oman STEPS 2025 Fact Sheets (Omani, non-Omani, total) & Data Books (main, gov., non-Omani) | MOH / WHO 2026 | cross-checks, expatriate parameters | - |
| National snapshot of NCD survey results (Arabic) | MOH 2026 | national cross-check | translation in docs/translations |
| MOH Health Facts leaflet 2025 | MOH National Center for Health Information | 2025 population (Omani 3,039,349; age shares), vital rates, immunisation coverage, notifiable diseases, dialysis, utilisation | `moh_health_facts_2025_population.csv` |
| MOH Births & Deaths Facts leaflet 2025 | MOH | Omani live births 2010-2025, sex ratio at birth, deaths by age 2025, governorate births/deaths | `births_omani_live_by_year.csv`, `deaths_omani_2025_by_age.csv` |
| Cancer Incidence in Oman 2021 (updated Oct 2025) & 2020 | MOH National Cancer Registry | 2021 Omani population by age/sex & governorate; incident cases by site x age x sex | `population_omani_2021_*.csv`, `cancer_registry_202{0,1}_cases_by_site_age_sex.csv` |
| Health Facts 2024 | MOH | trends | - |
| Muscat Annual Health Report 2022 (Arabic) | DGHS Muscat | diabetes/HTN registry trends, anaemia in pregnancy 20-34%, asthma registry | translation |
| Dhofar Health Indicators 2022 (bilingual) | DGHS Dhofar | Omani age indicators, dialysis incidence, MCH | translation |
| Dhofar Health Report 2023 | DGHS Dhofar | context | - |
| Statistical indicators with spatial data 2022 (GIS) | MOH | population by governorate & sex | translation |
| MCH indicators 2016 (Arabic) | MOH | context (font-encoded, partially legible) | - |
| Healthy-eating / fat / salt / sugar KAP executive summaries | MOH | lifestyle context | - |
| Annual Health Report 2025 (`data/raw/Annual_Report.pdf`) | MOH, National Centre for Health Information | care network: 273 institutions (Tables 3-3 to 3-13), beds by specialty (3-15 to 3-17), dialysis units (3-22), workforce (4-8, 4-10 to 4-13), outpatient visits by clinic (7-9, 7-16 to 7-20); checked extraction in `data/raw/moh_annual_report_2025/`; use of services ([UTILISATION](UTILISATION.md)): Omani birth rate (Table 1-2), population by nationality (1-3), visits per person and dialysis (7-1), visits per person by nationality, sex and age (7-2), visits by clinic type (7-9), referrals by receiving department (7-48, Figure 7-12), waiting time for a new outpatient visit (Figure 7-13), substance-use visits (8-41), outpatient morbidity by condition, age and sex (9-3, 9-4) | A |
| Age-specific fertility rates, Omani population, 2023 | National Centre for Statistics and Information, as tabulated by the Gulf Labour Markets, Migration and Population programme (https://gulfmigration.grc.net/oman-age-specific-fertility-rates-and-total-fertility-rates-omani-population-2006-2023/); read through a search summary, not checked against the NCSI table | age pattern of births (`config/epidemiology/fertility.yaml`); the level comes from the Annual Health Report | B |
| SQH 1st-quarter report 2026 | Sultan Qaboos Hospital | scanned images only - not machine-readable | - |
| Shifa self-registration consultation (Arabic) | MOH | EHR context | translation |
| Open-data spreadsheets (births 2024, OT operations 2025, OPD/A&E 2023) | MOH open data | metadata / context | translation |

## Literature and assumptions

The [care study](CARE_CALIBRATION.md#sources-and-parameter-mapping) identifies the appointment data used to model attendance. The [epidemiology files](../config/epidemiology/) also use Omani and regional estimates for genetics, liver disease, mental health and other conditions. The citation labels and estimates require independent verification before use in publications.

## Software

* The [engine configuration](../config/pipeline.yaml) pins the Synthea JAR by SHA-256. The [source catalog](../modules/vendor/gmf/catalog.json) records the exact Synthea and TIET-AI revisions and module blob IDs.
* The [TIET-AI notice](../modules/vendor/tietai/NOTICE.md) records original attribution for the 15 vendored additions. See [profile selection](OMAN_LOCALIZATION.md#what-the-two-profiles-cover) for how the pipeline resolves shared definitions.
