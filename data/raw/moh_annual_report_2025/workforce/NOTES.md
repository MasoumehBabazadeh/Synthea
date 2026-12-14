# Chapter 4 "Human Resources for Health" - extraction notes

Source: Oman MOH Annual Health Report 2025, PDF pages 124-159 (report pages 4-1 to 4-36). Reference date for all stock tables: 31 Dec 2025.
Method: values parsed from the pdftotext layer by `_work/build.py`; every table was also viewed as a page image except 4-3, 4-4, 4-7, 4-9, 4-15 and the continuation pages 141-143 (4-8) and 153-156 (4-14), which were taken from the text layer only and validated by the arithmetic checks below. Rows the text layer broke (merged/blank/wrapped cells) are hard-coded from the image and marked `HARD` in the script. Nothing is estimated; blank cells are empty strings, `n.a` is kept as printed. Columns named `*_derived` are arithmetic (total - omani), not printed.

## Files
| file | table | PDF p. | content |
|---|---|---|---|
| tables_index.csv | - | - | table number, title, report page, PDF page, year, coverage, nationality scope, file |
| t4-01_national_manpower_trend_1970_2025.csv | 4-1 | 126 | national staff numbers and ratios, 16 years |
| t4-02_t4-09_manpower_indicators_by_governorate.csv | 4-2, 4-9 | 127, 144 | 15 ratios x 11 governorates + national; 4-2 all providers, 4-9 MOH only |
| t4-03_manpower_by_category_and_sector.csv | 4-3 | 128 | 16 categories x MOH / governmental non-MOH / private |
| t4-04_manpower_omanization_by_category_and_sector.csv | 4-4 | 130 | same, Omani and total |
| t4-05_manpower_by_category_sector_sex_nationality.csv | 4-5 | 132 | same, by sex x nationality |
| t4-06_moh_manpower_trend_1985_2025.csv | 4-6 | 134-135 | MOH numbers and ratios, 12 years |
| t4-07_moh_omanization_trend.csv | 4-7 | 136 | MOH Omani/total by category, 5 years |
| t4-08_moh_manpower_detailed_category_sex_nationality.csv | 4-8 | 139-143 | MOH detailed cadres (nursing areas, 40 paramedical cadres, technical, support) by sex x nationality |
| t4-10_moh_manpower_by_governorate_and_national_hospital.csv | 4-10 | 145-147 | MOH categories x 11 governorates, 4 national hospitals, National HQ, Medical Services |
| t4-11_t4-12_moh_manpower_by_hospital.csv | 4-11, 4-12 | 148, 149 | 10 governorate hospitals; 6 wilayat hospitals (+4 ratios) |
| t4-13_moh_consultants_specialists_by_specialty_and_unit.csv | 4-13 | 150-151 | 29 specialties x 16 units, Omani and total |
| t4-14_moh_primary_care_staff_by_wilayat.csv | 4-14 | 152-156 | 9 cadres x 63 wilayats (number and per 10,000) |
| t4-15_t4-16_moh_recruits_and_leavers_2025.csv | 4-15, 4-16 | 157, 158 | MOH joiners and leavers in 2025 |
| fig4-06_reasons_for_leaving_moh_2025.csv | Fig 4-6 | 159 | percentages read off the chart; slice-to-legend mapping by colour/legend order (inferred) |
| reconciliation_log.csv | - | - | every arithmetic check (OK / MISMATCH / INFO) |

Figures 4-1 to 4-5 are charts of data already in the tables and were not transcribed.

## Definitions and footnotes that affect interpretation
- 4-1, 4-2: exclude Medical City Hospital for Military and Security Services. 1970 and 1975 are MOH only. Doctors were reclassified in 2015 to split consultants and specialists; earlier years have one merged figure.
- 4-2: "Muscat" includes Royal Hospital and governmental non-MOH. 4-9: "Muscat" includes Royal, Khawlah, Al Nahdah and Al Masarra hospitals.
- 4-3/4-4/4-5: "Governmental Non-MOH" = University Medical City, Oman Medical Specialty Board, Oman College of Health Sciences, Higher Institute of Health Specialities, Petroleum Development Oman. Private sector source is the Ministry of Manpower; the chapter text says it covers private clinics, private pharmacies and 36 private hospitals. Armed forces, Royal Oman Police and Diwan health services are not in this chapter.
- 4-6: MOH General Practitioners in 2025 include 963 doctors in training at the Oman Medical Specialty Board. "Medical Administrators" (318) are consultants, specialists or GPs already counted in those rows; not additive.
- 4-7: Medical Orderlies were upgraded to Health Assistants (explains 0 health assistants before 2022 and the fall in orderlies).
- 4-8: category 2.3 is labelled "Medical Officers" here and "General Practitioners (GP)" elsewhere; same number (4,643).
- 4-10: the "Muscat" column is Muscat governorate without the four national hospitals, which have their own columns. "National HQ" carries 1,001 GPs (992 Omani), which is where the OMSB trainees appear to sit (inferred from the size, not stated).
- 4-13: titled "Consultant & Specialists" but contains a "General Practice" row and totals 3,518 against 3,267 consultants + specialists in 4-3/4-10. No "Medical Services" column.
- 4-14: titled "at Primary Health Care Level", but for Musandam the doctors (172) and nurses (250) equal the whole MOH governorate workforce in 4-10, i.e. hospital staff are included there; for other governorates the figure is 31-61% of the governorate's doctors (92% in Al Wusta). The scope is therefore not uniform. The asterisk on "Wilayat*" has no footnote on these pages. "Other Para-Medical Staff" here is much larger than category 13 in 4-10 (e.g. Musandam 124 vs 41), so it must bundle other categories; the report does not say which.

## Reconciliation (see reconciliation_log.csv: 499 checks: 314 OK, 88 informational, 97 mismatches)
Reconcile exactly: 4-3 (sector sums, category sums, doctor grades), 4-4 and 4-5 against 4-3 and each other, 4-6 (all 12 years), 4-7 (all 5 years), 4-8 hierarchy except the rows below, 4-12, 4-15, 4-13 across units (each specialty's 16 units sum to its Total).
Do not reconcile (all transcribed as printed):
- 4-1, 2015: consultants 678 + specialists 3,116 + GPs 5,120 = 8,914, doctors printed 8,236.
- 4-1 vs 4-2: hospital beds per 10,000, national, 19.5 vs 16.4.
- 4-1 "Other Para-Medical Staff" 10,434 has no counterpart in 4-3 (category 13 = 4,351).
- 4-8 p143: White Collar Workers total 4,603 (4,604 in 4-10), Omani total 4,598 but Omani F+M = 4,601; Social Worker total 84, Omani 83, non-Omani 0.
- 4-10: the 17 unit columns do not sum to the "Total" column for 21 of 25 rows (doctors 7,838 vs 7,910; grand total 44,244 vs 44,340). Misprints: National HQ "14.2 Technicians" printed 1033% / 31 / 3; Dhofar "Teachers/Tutors" printed 0% / 19 / 29 (the Dhofar column total only works with 0); several "-100%" cells for 0/0.
- 4-11: Ibri categories sum to 1,082, total printed 1,110.
- 4-13: the 29 specialty rows sum to 3,503, Grand Total row 3,518 (9 of 17 columns short by 1-4). Against 4-10 consultants + specialists: 13 of 16 units agree exactly; Adh Dhahirah 380 vs 145 (380 is that governorate's whole doctor count, and 131 of the 167 "General Practice" entries are there), Al Nahdah 238 vs 141, North Al Batinah 389 vs 394.
- 4-14: Al Buraymi wilayats do not sum to the governorate row for 6 of 9 cadres (differences of 1-2); North Al Batinah doctors 504 vs 474. Bukha physiotherapists number cell is blank (rate 0.0). North Ash Sharqiyah laboratory numbers are printed with a decimal ("8.0"); stored as integers.
- 4-16: Staff Nurses, All Other Para-Medical, Other Support Staff and White Collar rows have non-Omani/Omani "Total" cells printed as 0/1/2 while the sex cells are populated; Health Assistants and Radiographers have a blank non-Omani female cell. Grand Total row itself is consistent (1,086 = 641 + 445).

## Not in this chapter
No table of GPs/medical officers by institution type, no staff by health centre / extended health centre / polyclinic / local hospital, no nurse or allied-health counts by specialty at facility level, no dentist or pharmacist specialty breakdown, no midwife count (only nurses assigned to "Delivery Suite" and "Midwifery Led-Care"), no optometrist row (only "Optical technician"), no nutritionist row separate from "Dietician", no specialty breakdown for private or non-MOH government doctors.

## Checker corrections
Independent check of every CSV against the PDF page images (PDF pp. 126-159), done after extraction.

**Result: no CSV cell was changed.** No transcription error, column shift, or Omani/non-Omani or male/female swap was found in any file.

Method and coverage
- Every data cell of every table was compared with the page image, not a sample: 4-1, 4-2, 4-3, 4-4, 4-6, 4-7, 4-9, 4-11, 4-12 at standard page resolution; 4-10 p146, 4-13 (pp150-151), 4-14 (pp152-156), 4-15, 4-16 and Fig 4-6 on 170-220 dpi renders; 4-5, 4-8 and 4-10 pp145/147 at standard resolution plus an automated row-by-row match of the CSV values against the pdftotext layer (all rows matched except wrapped rows, which were confirmed on the image).
- Column headers confirmed on the images: 4-5/4-8/4-15/4-16 are Total, then Non-Omani (Total, Female, Male), then Omani (Total, Female, Male) reading left to right on the English side; 4-4/4-7/4-10 are % Omani, Omani, Total; 4-13 is Omani, Total per unit; 4-14 is rate then number per cadre, cadres running Other Para-Medical, Asst. Pharmacists, Laboratory Technicians, Radiographers, Physiotherapists, Pharmacists, Dentists, Nurses, Doctors. 4-9 column order is the same as 4-2 (confirmed on the image, no longer an assumption).
- Fig 4-6 slice-to-reason mapping confirmed by slice colour against the legend swatches.
- Report page labels and PDF page numbers in every file and in tables_index.csv agree with the page footers.

Totals recomputed independently (all agree with the extractor's log)
- 4-1 2015: 678 + 3,116 + 5,120 = 8,914 vs 8,236 printed.
- 4-5: all 80 category x sector cells sum over sex x nationality.
- 4-8: all sex and nationality sums hold except White Collar Workers and Social Worker; top-level categories sum to the Grand Total for all 9 columns.
- 4-10: unit columns vs Total column: doctors 7,838 vs 7,910 (specialists 2,472 vs 2,495, GPs 4,594 vs 4,643, consultants 772 = 772); all staff 44,244 vs 44,340. Column sums fail only for North Al Batinah (5,404 vs 5,422 printed) and Dhofar (4,360 vs 4,331; the 29 Teachers/Tutors cell).
- 4-11: Ibri 1,082 vs 1,110 printed; the other nine hospitals sum. 4-12: all six hospitals sum.
- 4-13: every specialty row sums across the 16 units for both Omani and Total. Omani column sums all equal the Grand Total row. Total column sums are short in the Total column by 15 and in 8 unit columns by 1-4 (Adh Dhahirah 2, North Ash Sharqiyah 1, South Ash Sharqiyah 4, South Al Batinah 2, North Al Batinah 1, Ad Dakhliyah 2, Dhofar 1, National HQ 2). The line above that says "9 of 17 columns short by 1-4" should be read this way. The 16 unit Grand Totals do sum to 3,518.
- 4-14: governorate rows sum to doctors 2,710, nurses 5,346, dentists 284, pharmacists 501.
- 4-16: in the four rows with misprinted nationality "Total" cells the sex cells are usable and reconcile with the row total: Staff Nurses non-Omani 211 + 36 = 247, Omani 70 + 27 = 97, sum 344; All Other Para-Medical 25 + 23 = 48; Other Support Staff 4 + 170 = 174; White Collar Workers 4 + 168 = 172. The two blank non-Omani female cells (Health Assistants, Radiographers) are consistent with 0.

Correction to the extractor's reported key facts (not to any CSV)
- 4-14, Muscat governorate total (PDF p152): the summary stated "6 radiographers, 35 lab technicians". The table and the CSV give **79 laboratory technicians, 35 radiographers, 6 physiotherapists** (also 81 assistant pharmacists, 227 other para-medical). The summary had shifted these one column.

Presentation points left as they are
- "na" and "n,a" in 4-1 are stored as "n.a".
- 4-3, 4-4 and 4-5 have no coverage column; the sector column carries it.
- The unit label "Muscat Governorate (excl. national hospitals)" in 4-10 is the extractor's wording for the column printed as "Muscat"; the exclusion follows from the four hospitals having their own columns and is not a printed footnote.
- 4-13 prints "Khawlah.H*" with an asterisk and no footnote on either page.
