# Chapter Eight "Health Domains" - extraction notes

Source: /Users/massi/Synthea/data/raw/Annual_Report.pdf (MOH Oman, Annual Health Report 2025). Chapter 8 = PDF pages 300-422
(report page label 8-N = PDF page N+299). Data year 2025 unless stated; school tables = academic year 2024/2025; cancer = 2021.

## CSV schema (all files, long format, one fact per row)
table_no, table_title, pdf_page, report_page, year, provider_scope, nationality_scope, row_group, row_label, column, value, unit, note
- value is transcribed as printed (thousands separators and % signs removed). "-" = dash printed in the cell. Empty = blank/grey/absent cell (see note column).
- row_label "(group total)" = the bold subtotal row of row_group as printed (not computed).
- Only rows tagged "8-10 (derived)" are computed (sum over governorates by institution type); nothing else is derived or estimated.
- Governorate column names are normalised to one spelling; column order was confirmed on page images for 8-36, 8-40, 8-42, 8-43, 8-45, 8-46, 8-58, 8-61, 8-62.

## Files
| file | tables | PDF pages | scope |
|---|---|---|---|
| 01_fertility_centre.csv | 8-1, 8-2, 8-3 | 302-303 | MOH Fertility Center (Al Wattayah, Muscat); nationality not stated |
| 02_premarital_screening_congenital_deformities.csv | 8-4, 8-5, Fig 8-1, Fig 8-3 | 304-306 | provider not stated; all nationalities |
| 03_maternal_health_indicators.csv | 8-6 | 307 | MOH institutions, 1980-2025 |
| 04_births_moh_institutions.csv | 8-7, 8-8, 8-9, 8-10, 8-11 | 309-315 | MOH institutions, all nationalities |
| 05_epi_immunisation.csv | 8-16, 8-17 (2024-2025 rows only), 8-18, 8-19 | 331-335 | national EPI |
| 06_notifiable_infectious_diseases.csv | 8-12 (rows with unambiguous cells), 8-13, 8-14, 8-15 | 319-326 | national surveillance, all nationalities (HIV row Omani only) |
| 07_diarrhoea_ari_under5.csv | 8-20, 8-21 | 337-338 | MOH institutions, children <5 |
| 08_tb_hiv_malaria.csv | 8-22 (main rows), 8-27, 8-28, 8-29, 8-32 | 341, 345, 348, 355 | national programmes; TB split Omani/non-Omani; HIV Omani only |
| 09_eye_health.csv | 8-34, 8-35, 8-36, 8-37 | 362-366 | school health; MOH PHC; MOH secondary+tertiary |
| 10_ear_ent_health.csv | 8-38, 8-39, 8-40 | 368-371 | school health; MOH PHC; MOH secondary+tertiary |
| 11_mental_health.csv | 8-41, 8-42, 8-43, 8-44 | 373-380 | MOH institutions / hospital psychiatric clinics / polyclinic psychiatric clinics |
| 12_school_health.csv | 8-45, 8-46, 8-47, 8-48 | 388, 390-397 | school health programme |
| 13_cancer_registry.csv | 8-51, 8-52, 8-53, 8-54 | 401-403 | National Cancer Registry, Omani only, 2021 (8-51: 2007-2021) |
| 14_organ_transplantation.csv | 8-55, 8-56 | 404-405 | recipients / donors by age and sex, 2025 |
| 15_national_genetic_centre.csv | 8-57 | 408 | National Genetic Centre (Royal Hospital) |
| 16_physiotherapy_rehabilitation_disability.csv | 8-58, 8-59, 8-60, 8-61, Fig 8-19 | 412-415, 418 | MOH rehabilitation; 8-61 = National Records Center |
| 17_oral_dental_health.csv | 8-62, 8-63, 8-64 | 420-422 | school oral screening; MOH dental clinics |

Not extracted (present in PDF): 8-23..8-26 (TB by month / governorate, p343-344), 8-30 (PLHIV on ART by governorate, age, sex, p350-351),
8-31 (malaria vector control, p354), 8-33 (malaria case detection, p357), 8-49 (school environment, p398), 8-50 (health education sessions, p400),
8-17 rows 1981-2023, Figures 8-13, 8-15, 8-20, 8-21 (bar labels not assignable from text layer).

## Definitions / footnotes that affect interpretation
- 8-36, 8-37, 8-39, 8-40 footnote: "level of morbidity was redefined based on whether or not the specialty was present in the healthcare
  institution." i.e. "Primary" = institutions WITHOUT an ophthalmology/ENT specialist; "Secondary & Tertiary" = institutions WITH the specialty
  (this includes polyclinics/extended health centres that have the clinic). It is not a strict facility-type split.
- 8-36: "Managed PHC Eye care", "Referred as non-urgent cases", "Referred as urgent cases" are the report's own disposition groups.
- 8-39 lower block: OPD referrals for ENT patients from PHC to secondary/tertiary institutions by priority (Routine/Emergency/Urgent/Phone consultation).
- 8-41 = total visits with a mental-health diagnosis in all MOH institutions. Text p372: 8-42/8-43 show "distributions of first visits by hospitals
  and health centers that have a mental health clinic"; 8-44 = 8-42 + 8-43 by age and sex. "EHC" = Extended Health Centre = polyclinic.
  Al Masarra Hospital is the tertiary psychiatric hospital (220 beds).
- 8-6 footnote: since 2020 the source is the Births & Deaths Notification System.
- 8-12 footnotes: (i) imported; * travel associated; TB includes nationals and expatriates, pulmonary = sputum positive + negative; from 2018 mumps
  are lab-confirmed only; measles/rubella reporting format changed 2018; before 2002 hepatitis A/C/E merged in "unspecified"; pneumococcal and
  AES surveillance from 2018. Group A = notify within 24 h, Group B = within 7 days.
- 8-22 footnote: treatment success 2024 cohort = 201/(420-191)*100 = 88%.
- 8-29 footnotes: includes three cases discovered before the period; data changed over years, continuity with earlier reports not maintained.
- 8-45: school and student counts are from the Ministry of Education Statistical Report 2024/2025. Nursing-team columns "5//5 ... 1//5" are printed
  without definition (presumably days per week a nurse is at the school).
- 8-46/47/48 column headers as printed: "No", "Students Examined", "Newly Detected" under "Diseased Cases Detected"; "Investig./Mang. at School
  Clinic", "Referred to 2ry Care" under "Case Managed By School Health Services"; "Cured / Corrected", "Under Treatment" under "Status". The second
  header ("Students Examined") is evidently mislabeled (values behave like a subset of "No"); kept as printed.
- 8-51..8-54: latest National Cancer Registry report is for 2021, Omani only.
- 8-58: "Khawlah hospital" is listed as a separate row next to MUSCAT (the two rows are additive; the per-10,000 rate cells are merged across both rows).
- 8-61, Fig 8-20/8-21: source National Records Center, not MOH service statistics.

## Reconciliation results (printed totals vs sums of printed cells)
Reconcile exactly: 8-1 (age and sex), 8-2, 8-5 notifications (903), 8-7, 8-8, 8-9, 8-10 (every governorate block, grand total; derived type sums
equal 8-8 total 44,801 and 8-9 total 6,283), 8-13/8-14/8-15 (every row sum; totals identical across the three tables), 8-19, 8-21 count rows,
8-27, 8-28, 8-29 (rows transcribed in full), 8-35, 8-36 (rows, groups, grand total), 8-37 (rows, all 11 groups, grand total 202,899), 8-38,
8-39 (counts; % column sums to 99.9 by rounding), 8-40 (rows, groups, total 328,819), 8-42 and 8-43 (rows, groups, totals),
8-42 + 8-43 = 8-44 for every diagnosis except two rows (below), 8-45 column totals, 8-55, 8-56, 8-57, 8-58 (column totals and Omani + non-Omani),
8-60, 8-61, 8-62, 8-63.

Do not reconcile (kept as printed):
- 8-5: rates per 10,000 are inconsistent with the notification counts (e.g. South Sharqiyah 7 -> 173, North Sharqiyah 98 -> 15, Al Wusta 9 -> 2571).
- 8-11: year 2006 live births 44,116 vs weight bands 44,114.
- 8-12 vs others: pulmonary TB 2025 = 403 in 8-12/8-13 but 398 + 4 = 402 in 8-22/8-27/8-28; HIV 2024 = 235 and 2023 = 221 in 8-12 vs 234 and 219 in 8-29;
  malaria 2025 = 263 imported / 0 local in 8-12 vs 259 imported / 4 autochthonous in 8-32 (same for 2024: 338/0 vs 334/4).
- 8-16: Hepatitis A dose 1 total 67,701 vs over-one-year 67,014; stray numbers printed outside the grid on the Hep B and OPV dose-1 rows;
  the row labelled "First Dose" under PCV is labelled "Penta booster at 13 months" in Arabic.
- 8-22: "Total New Cases" includes clinically confirmed pulmonary cases in 2025 (398+4+56 = 458) but not in 2024 or 2023 (373+47 = 420; 457+33 = 490).
- 8-21: "Acute Otitis Media" row (Musandam 7,620; Dhofar 71,524; Muscat 62,665; total 156,334) sums correctly but is implausible against 8-39.
- 8-32: slides total != passive + active for 1990, 2014, 2023, 2024; 2019 classification 1,326 + 15 != 1,338.
- 8-41: grand total 104,390 vs sum of group totals 104,391 (Al Batinah South 8,014 vs 8,015).
- 8-44: Totals != Female + Male by 1-6 for 11 rows (e.g. grand total 14,292 vs 5,793 + 8,493 = 14,286).
- 8-42 + 8-43 vs 8-44: "Personal history of self-harm" 1 vs 6; "Physical violence" 7 vs 2.
- 8-46: group row "Renal failure" 24 vs its single child row 8. In 8-46/8-47/8-48 the three pairs of columns do not always add to "No".
- 8-59: age rows sum to 1,101,201 procedures / 348,084 visits vs printed 1,101,199 / 348,080.
- Fig 8-1 bar labels sum to 19,582 = Table 8-4 (2025), but bars could not be assigned to governorates from the text layer.

## Missing / illegible
- 8-48: the PDF has only two pages for this table (p396-397); the ENT, Mental disorders, Neoplasm, Musculoskeletal and Respiratory blocks are absent
  (printed total 16,458 vs 15,713 for the blocks present). Its title repeats "(Grade One)"; page 396 has three overprinted headers. Which grade it
  covers cannot be determined from the report (8-46 = Grade One, 8-47 = Grade Seven).
- 8-42: rows "Nonorganic hypersomnia" and "child abuse" are not printed. 8-43: "child abuse" row has 9 dash cells for 14 columns.
- 8-14: Rabies row has 11 cells for 12 columns (all zero).
- 8-12: rows with fewer than 17 cells (pneumococcal, COVID-19, monkeypox, malaria local) were assigned left-aligned from 2025; rows whose cells could
  not be assigned (cholera, CCHF imported/local split, measles/rubella lab-confirmed, CRS, hepatitis D, schistosomiasis, AES, leprosy by nationality)
  are omitted from the 8-12 extract; their 2025 values are in 8-13.
- 8-22: clinically-confirmed and MDR rows have 8 and 6 cells for 15 year columns; assigned left-aligned, unverified beyond 2025.
- 8-29: age rows 0-4 and 5-14 and "Dead Female" have blank cells; only the Total column was transcribed for them.
- 8-34: row "Normal" is blank; percentages printed as 0.00.
- 8-60: Musandam and Al Wusta have one blank cell; assigned to "Transferred to Secondary Care" because only that assignment reproduces both column totals.
- 8-64 lists 9 institutions with no total row (they sum to 56,060 of the 544,788 dental visits in 8-63).

## Checker corrections
Independent transcription check of all 17 CSVs against the PDF. Method: (1) every non-empty, non-dash, non-derived value searched as a number
token in the text layer of its pdf_page (0 unexplained misses; the only misses are the literal strings "na", "n.a.", "N.A.", "544(i)", "151£",
all printed as such); (2) every table page rendered to an image (110-200 dpi) and the CSV pivoted back to the printed layout and compared with
the image, including header order, dash and blank positions; (3) printed row/column totals recomputed where the table has them.
Statements below supersede the extractor's text above where they conflict.

### Values / labels changed in the CSVs
1. 02, Fig 8-3 (p305) - 4 of 5 values were on the wrong year. The extractor sorted the data labels ascending. As printed on the chart:
   2021 = 94, 2022 = 123, 2023 = 74, 2024 = 99, 2025 = 172 (was 74, 94, 99, 123, 172). Fixed.
2. 16, Table 8-60 (p414) - the last two column headers were swapped on all 13 rows (26 cells). Printed order, English and Arabic agreeing, is
   All Goals Achieved | Goals Partially Achieved | No Goals Achieved / Patient Refused | Patients come for Registration only | Transferred to
   Secondary Care. So as printed: "Patients come for Registration only" total = 118 (blank for Musandam and Al Wusta) and "Transferred to
   Secondary Care" total = 106,307. Fixed to match the print. The "Missing / illegible" line above that assigns the blank cells to "Transferred to
   Secondary Care" is wrong: the blanks are in the "Registration only" column.
   CAVEAT (inferred, not verifiable from the report): 106,307 transfers to secondary care against 13,504 discharges with any outcome is implausible,
   and no narrative text in the section mentions either figure. The report itself may have transposed these two headers. The CSV now records what is
   printed; do not use this table to set a primary-to-secondary rehabilitation referral rate without confirmation from MOH.
3. 06, Table 8-14 (p323), Rabies row - the blank cell is under Al Batinah North, not Muscat. Fixed: Al Batinah North = empty, Muscat = 0.
4. 12, Table 8-48 (p396-397) - grade identified. The Arabic title reads "الصف العاشر" (Grade Ten); the English title repeats "Grade One" by
   misprint. table_title and note updated on all 329 rows; no value changed. The statement above that the grade "cannot be determined" is superseded.
   Page 396 has one normal header at 140 dpi, not "three overprinted headers". The missing middle page is confirmed: p396 = report page 8-97 and
   p397 = 8-98 are consecutive, so the ENT, Mental disorders, Neoplasm, Musculoskeletal and Respiratory blocks of Grade Ten are absent from the PDF.
5. 17, Table 8-64 (p422) - provider_scope updated: the Arabic title says "specialised dental clinics" (عيادات الأسنان التخصصية), which the English
   title omits. This explains why the 9 institutions total 56,060 of the 544,788 visits in 8-63. No value changed.

### Gaps filled from the page image (previously empty or omitted)
6. 02, Fig 8-1 (p304) - the 11 bars are assignable on the image; row_label was "UNASSIGNED bar label". Now: Muscat 5,349; Dhofar 2,023;
   Musandam 112; Al Buraymi 349; Ad Dakhliyah 2,360; North Batinah 1,476; South Batinah 2,801; South Sharqiyah 694; North Ash Sharqiyah 2,351;
   Adh Dhahirah 2,051; Al Wusta 16 (sum 19,582 = Table 8-4, 2025).
7. 08, Table 8-29 (p348) - period cells added for the five rows that had only a Total (60 cells, blanks kept empty; each row sums to its printed
   total). Columns 2025, 2024, 2023, 2022, 2021, 2016-2020, 2011-2015, 2006-2010, 2001-2005, 1996-2000, 1991-1995, 1984-1990:
   Male 0-4 (47): blank, 3, blank, 1, blank, 5, 7, 11, 4, 4, 9, 3
   Male 5-14 (71): blank, blank, blank, blank, 1, 3, 6, 5, 10, 6, 16, 24
   Female 0-4 (43): blank, 1, 1, 1, 1, 3, 11, 8, 2, 7, 7, 1
   Female 5-14 (51): blank x5, 4, 4, 5, 4, 6, 11, 17
   Dead Female (387): blank, 1, 2, 1, 1, 22, 30, 39, 52, 64, 121, 54
8. 08, Table 8-22 (p341) - left alignment of the short rows confirmed on the image (clinically confirmed pulmonary = 2025..2017; MDR-TB =
   2025..2020, the cells for 2018-1991 carry "Reporting started from 2019 onwards"); notes changed from "NOT verified" to confirmed.
   Added (53 cells): rows "Cured Cases Re infected", "Lost Cases Resuming Treatment", "Cases Transferred out of Oman (Omanis)" for all 15 year
   columns, and the eight printed zeros (2024-2016) of "Cases on treatment on 31st Dec." (2025 = 213; 2015-1991 blank).

### Checked, no change
- 01 (8-1, 8-2, 8-3): all 143 cells. 03 (8-6): all 98 cells. 13 (8-51..8-54): all 75 cells. 15 (8-57): all 27 cells.
- 04 (8-7..8-11): every row of all seven pages; derived type sums recomputed. Ad Dakhliyah has a second, all-zero "Local Hospitals" row printed
  in both languages (kept).
- 05 (8-16, 8-17 2024-25, 8-18, 8-19): all cells; Tdap 2025 column = 58,015.
- 06: 8-12 transcribed rows on both pages, 8-13, 8-14, 8-15 every row. The 8-12 rows the extractor omitted (cholera, CCHF split,
  lab-confirmed measles/rubella, CRS, hepatitis D, schistosomiasis, AES, leprosy by nationality) are legible on the image but were NOT added.
- 07 (8-20, 8-21): all cells. 08: 8-27, 8-28, 8-32 all cells; 8-22 and 8-29 all previously transcribed cells.
- 09 (8-34..8-37): all cells incl. dash positions. 8-34 omits the "Cases of Trachoma:" header row (prints 0) and the blank "Normal" row.
- 10 (8-38, 8-39, 8-40): all cells. 11 (8-41..8-44): all eight pages row by row; confirmed on the image that "Nonorganic hypersomnia" and
  "child abuse" are not printed in 8-42 and that 8-44 prints Female before Male.
- 12: 8-45 all cells and column sums; 8-46, 8-47, 8-48 every row.
- 14 (8-55, 8-56): all cells. 16: 8-58, 8-59 (Omani / non-Omani blocks in the right order), 8-61, Fig 8-19 all cells.
- 17: 8-62, 8-63, 8-64 all 369 cells; Female block precedes Male in print as in the CSV; all row and column totals recompute exactly.

### Corrections to the extractor's reported key facts (CSV values were right, the summary was wrong)
- Table 8-37 (p366): the 43,129 is Ash Sharqiyah SOUTH, not North. North Ash Sharqiyah = 9,426; Muscat = 38,599.
- Table 8-60 (p414): as printed, registration only = 118 and transferred to secondary care = 106,307 (the extractor reported the reverse); see item 2.
- Table 8-48: covers Grade Ten (see item 4).

### Not verified by the checker
- Tables the extractor did not extract (8-23..8-26, 8-30, 8-31, 8-33, 8-49, 8-50, 8-17 rows 1981-2023, Figures 8-13, 8-15, 8-20, 8-21).
- Whether the 8-60 headers are misprinted in the source (item 2), and the other internal inconsistencies of the report listed under
  "Do not reconcile"; these are properties of the print, not of the transcription.
- Arabic row labels were used only to confirm column and row order, not compared word by word with the English labels.
