# Extract: context + other providers (Chapters 1, 2, Table 6-4, Chapter 10, glossary)

Source: `/Users/massi/Synthea/data/raw/Annual_Report.pdf` (MOH Oman, Annual Health Report 2025).
All values are transcribed as printed. Blank = blank/shaded/not available in the report (the `note` or
`footnote_marker` column says which). Nothing was estimated. The only computed values are in
`sector_shares_2025.csv`, where every computed row is labelled `DERIVED`.

Method: values were taken from `pdftotext -layout` page text and, for every table where cells were
blank, merged or column assignment was ambiguous (1-2, 2-1, 6-4, 10-1, 10-2, 10-3, 10-4, 10-5, 10-6,
10-7, 10-8, 10-9, 10-10, 10-11), checked against the rendered page image. Hand-typed tables were
compared programmatically against the pdftotext token multiset. Build scripts are in `work/`
(`build1.py` .. `build4.py`); `reconciliation_log.txt` holds all 256 checks (214 OK, 42 FAIL; every FAIL is
explained below and is a property of the printed report, not of the transcription, except where stated).

## Files

| File | Table | Title | Report page | PDF page | Year | Provider scope | Nationality scope | Rows |
|---|---|---|---|---|---|---|---|---|
| t1-1_population_characteristics.csv | 1-1 | Population Characteristics (Omani Population) | 1-4 | 41 | 1995-2025 (11 yrs) | national (NCSI) | counts: Omani / expatriate / total; indicators: Omani only | 154 |
| t1-2_vital_statistics.csv | 1-2 | The most Important vital Statistics | 1-5 | 42 | 1995-2025 (12 yrs) | national (NCSI) | Omani / Non Omani / Total | 204 |
| t1-3_population_age_sex.csv | 1-3 | Population Distribution according to Sex and Age (End-year population for 2025) | 1-9 | 46 | end-2025 | national (NCSI) | total and Omani | 286 |
| t1-4_population_governorate.csv | 1-4 | Population Distribution according to Health Governorates and Sex (End-year 2025) | 1-10 | 47 | end-2025 | national | all (with % expatriates) | 72 |
| t1-5_population_wilayat.csv | 1-5 | Population Distribution according to Health Governorate and Wilayats (End-year 2025) | 1-11, 1-12 | 48-49 | end-2025 | national | total / expatriate / Omani | 225 |
| t2-1_health_indicators.csv | 2-1 | Health Indicators | 2-2 .. 2-5 | 63-66 | 1970-2025 (16 yrs) | national unless marked # (MOH data); manpower excludes Armed Forces Medical Services | demographic and mortality indicators: Omani; rest: all | 960 |
| t6-4_medicine_consumption_governorate.csv | 6-4 | Consumption of Medicine and Surgical Consumables & Instruments According to Health Governorate for 2025 | 6-7 | 202 | 2025 | MOH only | n/a | 75 |
| t10-1_nonmoh_gov_facilities.csv | 10-1 | Governmental Health Facilities other than MOH as on 31-12-2025 | 10-2 | 507 | 2025, 2024 | non-MOH government | n/a | 90 |
| t10-2_nonmoh_gov_hr.csv | 10-2 | Human Resources for Health in Government Health Sectors other than MOH as on December 31, 2025 | 10-3 .. 10-6 | 508-511 | 2025 | non-MOH government, EXCLUDING Medical City Hospital for Military and Security | Omani / non-Omani x sex | 984 |
| t10-3_umc_doctors_by_specialty.csv | 10-3 | University Medical City Medical Doctors (Consultant & Specialists) by Specialty as on 31 December 2025 | 10-8, 10-9 | 513-514 | 2025 | SQUH and SQCCCRC only | total and Omani | 198 |
| t10-4_nonmoh_gov_utilisation.csv | 10-4 | Utilization of Health Services other than MOH during 2025 | 10-10, 10-11 | 515-516 | 2025, 2024 | non-MOH government | all | 330 |
| t10-5_private_institutions_trend.csv | 10-5 | Developments in Private Sector Health Services and institutions over the past years | 10-12 | 517 | 2010-2025 (8 yrs) | private | n/a | 152 |
| t10-6_private_institutions_governorate.csv | 10-6 | Hospitals, Clinics and Pharmacies in Private Sector by Health Governorate as on December 31, 2025 | 10-13 | 518 | 2025 | private | n/a | 216 |
| t10-7_private_manpower_trend.csv | 10-7 | Manpower in Private Health Sector over the past years | 10-14 | 519 | 1995-2025 (11 yrs) | private | all | 165 |
| t10-8_private_manpower_governorate.csv | 10-8 | Manpower in Private Health Sector by Health Governorate as on 31/12/2025 | 10-16 | 521 | 2025 | private | Omani and total | 480 |
| t10-9_private_manpower_category.csv | 10-9 | Manpower in Private Health Sector (Hospitals And Clinics) by Category as 31/12/2025 | 10-17 | 522 | 2025 | private | Omani / non-Omani x sex | 160 |
| t10-10_private_opd_by_institution.csv | 10-10 | Outpatient Visits to Private Health Sector institutions by Type of Institution, Nationality Status, Sex and Age Group during 2025 | 10-18 | 523 | 2025 | private (reporting facilities only) | Omani / non-Omani / total | 214 |
| t10-11_private_opd_by_governorate.csv | 10-11 | Outpatient Visits to Private Health Sector institutions by Health Governorate, Nationality Status, Sex and Age-Group during 2025 | 10-19 | 524 | 2025 | private (reporting facilities only) | Omani / non-Omani / total | 276 |
| t10-12_private_lab_radiology.csv | 10-12 | Laboratory & Radiological Procedures performed in Private Health care Facilities during 2024 & 2025 | 10-20 | 525 | 2024, 2025 | private | all | 30 |
| narrative_definitions.csv | - | Verbatim narrative: institution types, levels of care, referral, visit definitions, other providers | various | 38-72, 124-125, 208-209, 506, 528-540 | - | - | - | 41 |
| sector_shares_2025.csv | derived | MOH vs other government vs private: facilities, beds, workforce, utilisation | - | 64, 73, 128, 210-211, 507, 515-517, 522-525 | 2025 | all three sectors | all | 109 |
| reconciliation_log.txt | - | every arithmetic / cross-table check | - | - | - | - | - | 256 lines |

Figures 1-1 .. 1-5, 10-1, 10-2 are charts/maps without printed data labels; not transcribed.
PDF pages 58-61, 67-69 and 526 are blank divider pages.

## What the sections do and do not contain

- **Chapter One has no three-tier / referral-chain narrative.** It covers geography, demography, the MOH
  organisational structure (Royal Decree 10/2024), planning history and two policies. The levels of care
  are described only by the institution-type definitions in Chapter Three (PDF 70-72), which are
  transcribed verbatim in `narrative_definitions.csv` because the task needs them.
- **The glossary (Appendix A-1, PDF 528-541) does not define** health centre, extended health centre,
  polyclinic, local/wilayat/governorate hospital, national referral hospital, new visit, repeat visit or
  referral. It defines Outpatient Visit, Hospital Outpatient, Inpatient, Inpatient Discharge, Hospital Bed
  and the rate formulas. All transcribed.
- **"Polyclinic" is never defined.** In MOH tables it appears only as a synonym for extended health centre
  in facility names ("BAWSHAR EXTENDED HEALTH CENTER (POLYCLINIC)", "SAHAM EXTENDED HEALTH CENTER
  (POLYCLINIC)", PDF 415; also "AS SEEB EXTENDED HEALTH CENTER (POLYCLINIC)", PDF 422 - page reference corrected by checker). In Chapter Ten it is a private licence category.
- **Table 6-4 does not list drug groups.** It is MOH consumption value by governorate / Royal Hospital /
  Khawlah Hospital / Central, split into Drugs, Surgical Instruments and Consumables, Laboratory Items,
  General & Linen. The currency unit is not printed on the table (chapter context: Omani Rial - inferred,
  not printed on the page).
- **Chapter Ten has no private-sector table by clinical specialty** (neither doctors nor visits), although
  the chapter introduction says visits are shown by "clinical specialty". Private doctors are available only
  as consultant / specialist / GP, by governorate and by nationality/sex.
- **Chapter Ten has no private admissions, discharges, deliveries or surgery.** Private utilisation =
  outpatient visits (10-10, 10-11) and lab/radiology counts (10-12) only.
- **Royal Oman Police, Diwan of Royal Court and Armed Forces are not listed separately.** The 2025 report has
  one column "Medical City Hospital for Military and Security Services" (6 hospitals, 1,105 beds, 74
  dispensaries/PHC centres). PDO has no hospital (11 clinics, 36 observation beds). The other two providers
  are Sultan Qaboos University Hospital (SQUH) and Sultan Qaboos Comprehensive Cancer Care and Research
  Centre (SQCCCRC), together called "University Medical City".

## Definitions / footnotes that change interpretation

- Table 1-1: source NCSI mid-year estimates; life expectancy before 2010 from Ministry of National Economy;
  "married females" from the 2020 E-Census (2020), World Health Survey 2008 (2010-2013), National Health
  Survey 2000 (before 2010). Table 1-3, 1-4, 1-5 are END-year 2025 populations (5,359,557), the same number
  Table 1-1 prints under 2025 although its footnote says mid-year.
- Table 1-1 age dependency ratio label: "Below 15 & over 65 years to population 15-65"; the glossary formula
  uses 60 instead of 65.
- Table 2-1: all indicators national unless stated; "Data of health manpower do not include Armed Forces
  Medical Services"; `#` = MOH data; `Q` = data for 1971; `+` = 1981; `++` = 1972; `*` TFR = 1978/1988;
  `**` TFR = 1976-1980; `*114.3` MOH development expenditure 2021 = amount raised to settle advances for
  AsSwaiq, Khasab and Sultan Qaboos hospitals. "Mean No. of Outpatient Visits (per person per year)" = 3 in
  2025 is computed from MOH visits only (16.12 M / 5.36 M), i.e. it excludes other government and private.
  2025 ratios are printed rounded to integers (Bed/Doctor 1, Bed/Nurse 0, Nurses/Doctor 2).
- Outpatient visit (glossary): a visit to one clinic; three clinics in one hospital on one day = three visits.
  Encounter counts in a simulator calibrated to these numbers must count clinic attendances, not patient-days.
- Medical officer = general practitioner (glossary). Working days per year used by the report = 220.
- Table 10-2 excludes the Medical City Hospital for Military and Security (Chapter Ten narrative), and its
  Grand Total includes three non-care bodies: Oman Medical Speciality Board (262 staff, 4 doctors), Higher
  Institute for Health Specialties (89, 0 doctors), Oman College of Health Sciences (581, 1 doctor).
- Table 10-3: "SQU" = Sultan Qaboos University Hospital, "SQRCCC" = the cancer centre (the table's own
  abbreviation). Consultants + specialists only (medical officers excluded). Code 31 has only an Arabic
  label (genetics and genomics laboratories; translation mine). Neurology is printed as 0 at both
  institutions; adult neurologists are presumably counted under Internal Medicine (inference, not stated).
- Table 10-4: grey cells = not applicable/not collected (all PDO inpatient cells; Medical City lab detail).
  Medical City reports only totals for lab, radiology, dental, surgery and OPD, and NO discharges (2025
  blank, 2024 "0"), so the "Total" discharges (29,870) are SQUH + SQCCCRC only. "Bed Occupancy rate" is
  printed as "1" (a fraction formatted without decimals) - unusable. Deaths source: Birth and Death
  Notification system. "A/E Visit" is a new 2025 row counted inside Total OPD Visits.
- Tables 10-7, 10-8: `*` = data source for 2023, 2024, 2025 is the Ministry of Manpower (labelled "Ministry
  of Manpower" in English, Ministry of Labour in Arabic). This causes a series break: Health Administrators
  15 (2022) -> 910 (2023); Other Staff 1,626 -> 9,965; total 15,605 -> 25,596.
- Table 10-5: for 2010-2022 Polyclinics and Medical Centers are one merged cell; categories "General Clinics
  in Private Educational institutions", "Medical fitness Centers", "Others", "Optical Shops" exist only from
  2023.
- **Table 10-11 last row: "Coverage percentage of private clinics data" = 18% nationally** (Al Wusta 5%,
  Adh Dhahirah 22%, Ash Sharqiyah North 51%, Ash Sharqiyah South 100%, Al Batinah South 90%, Al Batinah
  North 19%, Ad Dakhliyah 2%, Al Buraymi 100%, Musandam 100%, Dhofar 23%, Muscat 3%). The row is not
  explained; read literally, the 4,911,820 private outpatient visits come from a minority of private
  facilities, so private outpatient volume and any private share computed from it are a lower bound.
- Tables 10-10: some cells carry decimals as printed (e.g. 5453.16, 2389.64) and the first
  "% of Non-Omani to total" cell is printed as 0.57855819 (unformatted). Kept as printed.
- Table 10-12: private lab tests rose 132% and radiology 67% in one year - reporting coverage change is the
  likely cause (inference), not activity.

## Reconciliation results

Reconcile exactly (see log): 1-3 (age rows = totals, both populations); 1-4 (governorates = national);
1-5 (63 wilayats = 11 governorate totals = national, and = Table 1-4); 10-1 (2025 and 2024); 10-2 (six
providers = Grand Total for all 20 categories x 7 measures; nationality and sex sub-totals; doctor
sub-categories); 10-3 (specialties = grand totals; = Table 10-2 consultants + specialists: SQUH 387 = 199 +
188, SQCCCRC 139 = 71 + 68); 10-4 all 2025 provider-sum checks; 10-5 2022-2025; 10-6 (all rows and columns);
10-7 (all years except 2015 total); 10-8 (rows, columns, Omani <= total); 10-9 (all; = 10-8 = 10-7 2025);
10-11 (rows, columns, Omani + non-Omani; = 10-10 total); 10-12; hospitals 54 + 8 + 36 = 98; doctors,
dentists, pharmacists, nurses MOH + non-MOH + private = national totals in Tables 4-3 / 2-1; government
health centres 219 + 86 = 305.

Do not reconcile (as printed):

1. Table 1-1, year 2000: Omani 1,777,685 + expatriates 623,571 = 2,401,256; printed total 2,401,257.
2. Tables 1-1 / 1-2 vs 2-1 disagree for older years: life expectancy 2020 76 vs 75.7; Omani CBR 2020 28.2
   vs 28.6 and 2010 31 vs 29.2; TFR 2020 3.5 vs 3.6, 2010 3.7 vs 3.25; IMR 2010 9.3 vs 10.2; U5MR 2010
   11.3 vs 12.3; CDR 2010 3.3 vs 2.9. 2021-2025 agree.
3. Table 6-4: five rows and the grand-total row differ from their components by 1-2 (rounding).
4. Table 10-2: the printed "% Omani" is wrong in 12 cells (e.g. SQCCCRC consultants printed 0%, counts give
   36/71 = 51%; SQCCCRC dentists 0% vs 3/4; OMSB consultants 0% vs 2/2). Use the counts.
5. Table 10-4, 2024 "Total" column (16 rows, not 15 - see "Checker corrections"): for lab, radiology, dental and dispensary/total OPD rows the printed
   2024 totals exceed the sum of the four providers shown (e.g. Total OPD 2,202,974 vs 1,984,880; dental
   extractions 1,933 vs 1,009). The 2024 totals appear to have been carried from the previous report with a
   different provider set (inference). All 2025 totals equal the sum of the providers.
6. WITHDRAWN BY CHECKER (was: Table 10-4 lab "Total Tests" differ from the five test types). The printed
   lab Total Tests equal the sum of the test types exactly for PDO, SQUH and SQCCCRC in both years. The
   earlier differences came from the extractor's check picking up the radiology "Others" row instead of the
   laboratory "Others" row. See "Checker corrections".
7. Table 10-4 discontinuities: SQUH hospital OPD 403,003 (2024) -> 122,807 (2025); SQUH total OPD 431,529
   -> 205,885; Medical City dispensary OPD 498,090 -> 284,880; Medical City radiology 171,538 -> 86,885;
   Table 10-1 SQUH Medicine beds 56 -> 128 and Others 176 -> 74. Printed as such; 2025 SQUH OPD looks
   incomplete.
8. Table 10-5: printed "Clinics & Diagnostic Clinics" totals for 2010, 2015, 2020, 2021 (989; 1,268; 1,513;
   1,791) exceed the sum of the printed sub-types (814; 1,045; 1,230; 1,471). Table 2-1 "Number of Private
   Polyclinics/Clinics" prints the sub-type sums for 2010-2020 and 1,502 for 2021.
9. Table 10-7, 2015: categories sum to 9,954; printed total 9,886.
10. Table 10-10: Polyclinic & Special Clinics / Female column: age rows sum to 887,838; printed 887,836.
11. Hospital beds: MOH 5,289 (Table 3-1) + non-MOH government 1,651 + private 1,854 = 8,794; Table 2-1 prints
    8,786.
12. Chapter Ten narrative: "radiological procedures was 231,296 thousand" (table: 231,296).
    Chapter Seven narrative: MOH discharges "313,798" vs Table 7-1 312,555 (table value used).
13. Log line "NARRATIVE verbatim snippets ... 'In 2025, The number of manpower'": a verifier artefact (the
    sentence breaks across a line with interleaved Arabic-column digits); the text was read directly from
    PDF page 506 and is as printed.

## Not verified

- Tables 1-1, 1-3, 1-4, 1-5, 10-12 were not compared against page images cell by cell (pdftotext rows were
  regular and all sums reconcile); 1-3 header-to-column mapping was confirmed arithmetically (males + females
  = total, sex ratio = males/females).
- Cross-reference inputs in `sector_shares_2025.csv` taken from Tables 3-1, 4-3 and 7-1 (outside this
  extract's sections) were read from pdftotext only, not from page images; Table 4-3 sums reconcile.

## Checker corrections

Independent check of every file against the PDF page images (Read tool) and the pdftotext layer, plus an
independent recomputation of all row/column sums (script outside this directory). Cells compared with the
page image: all cells of 1-1, 1-2, 1-3, 1-4, 1-5, 2-1, 6-4, 10-1, 10-2, 10-3, 10-4, 10-5, 10-6, 10-7, 10-8,
10-9, 10-10, 10-11, 10-12 (about 5,400 cells), and the cross-reference inputs from Tables 3-1 (PDF 73),
4-3 (PDF 128) and 7-1 (PDF 210-211) used in `sector_shares_2025.csv`. Column-header assignment (Omani /
non-Omani, male / female, 2025 / 2024, governorate order, SQU / SQRCCC) was confirmed on the images for
every table. The page images were read at screen resolution; where a digit was small the text layer was
used to confirm it, and the two agreed everywhere.

Changes made:

1. `t1-3_population_age_sex.csv`, Total row of both populations: the value 100 was labelled
   `cumulative_pct`; on the page the Cumulative cell of the Total row is blank and the 100% sits in the
   Total "%" column. Relabelled to `total_pct` (2 rows). No number changed.
2. `narrative_definitions.csv`, row "Polyclinic (MOH)": the page reference "PDF 258, 415, 422" was wrong.
   PDF 258 contains no "(POLYCLINIC)" facility name. Bawshar and Saham are on PDF 415; PDF 422 carries
   "AS SEEB EXTENDED HEALTH CENTER (POLYCLINIC)". Text and `pdf_page` corrected (258 -> 415). The same
   reference in this file was corrected.
3. NOTES item 6 withdrawn. Table 10-4 laboratory "Total Tests" equal the sum of the five test types for
   every provider that reports them: PDO 2025 292,912 and 2024 285,298; SQUH 2025 4,000,281 and 2024
   4,003,652; SQCCCRC 2025 650,492 and 2024 560,161. Lines 122-127 of `reconciliation_log.txt` are false
   failures (the "Others" row of the Radiology section was used in place of the Laboratory "Others" row).
4. NOTES item 5: the 2024 "Total" column of Table 10-4 disagrees with the providers shown in 16 rows, not
   15. The missing one is Laboratory "Others" 2024: providers sum to 327,901, printed total 335,823.

No transcribed number in any table CSV was found to be wrong.

Additional as-printed inconsistencies found by the checker (the CSVs are faithful to the page):

- Table 10-11, "Average visits per day", Adh Dhahirah column: printed 17 / 85 / 127 / 166 / 395, which do
  not correspond to that governorate's printed visit counts (7,325 / 38,444 / 57,106 / 70,476 / 173,351 give
  about 20 / 105 / 156 / 193 / 474). All other governorates agree with visits / 365 or / 366. In the same
  column the non-Omani counts look implausible (5-14 years 28,806 and 60+ 48,799 against 14,664 for 15-59).
  Treat the Adh Dhahirah private-visit column with caution.
- Table 10-1 "Total" beds by specialty (125 + 186 + 40 + 103 + 92 = 546) cover SQUH and SQCCCRC only; the
  1,105 Medical City beds have no specialty split, so the specialty rows do not add to the 1,651 total.
- Table 10-4: SQCCCRC 2025 Total Dental Activities is printed as 3,729 with no component rows.
- Chapter Seven narrative (PDF 208): the English text gives 313,798 MOH discharges, the Arabic text on the
  same page gives 312,555, which is the Table 7-1 value.

Not checked by the checker: the glossary rows of `narrative_definitions.csv` were verified against the text
layer only (sentence matching plus targeted grep), not against page images; Figures were not examined.
