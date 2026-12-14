# Chapter Nine "Morbidity and Mortality" - extraction notes

Source: /Users/massi/Synthea/data/raw/Annual_Report.pdf (Oman MOH Annual Health Report 2025), PDF pages 426-501
(report page labels 9-1 .. 9-76; report page = PDF page - 425). Chapter text: PDF 426-427. Tables 9-1 .. 9-41 all present.
Figures only (not extracted): PDF 429, 448, 454, 458, 478, 486, 490, 493. PDF 459 and 502-505 are blank.

Scope of every table: MOH institutions only (no SQUH, Armed Forces, ROP, private), all nationalities combined
unless a nationality column is given (9-24, 9-29..9-31, 9-38, 9-39). Year 2025 unless a year column is given.
Exception: 9-40/9-41 footnote - "Case definition of Treatment abroad has been updated including all Government Health
Institutions (Not only MOH) & abroad from 2023 include Private Hospitals inside Oman".

## Method
Words + bounding boxes from `pdftotext -bbox-layout`; rows rebuilt by y-coordinate, cells assigned to columns by
x-coordinate (blank cells stay blank). Row labels are canonical (typos normalised, same wording across tables) and applied
by printed row order; each list was fuzzy-checked against the label text on the page (work/labchk.py). Page images were
read for 9-3 (pp 431-432), 9-15 (456), 9-17 (463), 9-20 (469), 9-24 (473), 9-35 (494), 9-38/9-39 (497-498), 9-40/9-41 (499-501).
9-24, 9-38, 9-39 were keyed by hand from the image (merged cells). Scripts: work/build.py, work/verify.py; check output:
work/verify_results.txt. `value` is numeric (empty when the cell is blank, "-", "n.a." or "#DIV/0!"); `value_as_printed`
keeps the printed token where the file has that column.

## Files
See tables_index.csv (table_no, title, pdf pages, report pages, year, scope, unit, csv file).
- t9-01 .. t9-06: outpatient morbidity. RATES ONLY (per 10,000); the report prints no outpatient counts by disease
  except the yearly grand total in 9-1.
- t9-07_09, t9-10: outpatient external causes (counts) by age/sex and by governorate.
- t9-11, t9-12, t9-13: inpatient trend / governorate rates / discharges by ICD-10 chapter 1990-2025 (counts).
- t9-14: inpatient discharges by condition x governorate, with Khoula Hospital and Royal Hospital as separate columns (counts).
- t9-15, t9-16_18: inpatient rates per 10,000 by governorate and by age/sex.
- t9-19: leading inpatient causes per age band (counts, % of band).
- t9-20, t9-21_23: inpatient external causes (counts).
- t9-24 .. t9-39: hospital deaths (age, sex, nationality, cause, governorate, hospital), death rates, leading causes,
  external-cause deaths, deaths on arrival.
- t9-33: discharges and deaths for each of 55 MOH hospitals (+ governorate totals).
- t9-40, t9-41: treatment abroad by treatment classification x country (2025) and by country 1990-2025.

## Definitions / footnotes that affect interpretation
- Chapter text (PDF 426): "About 15.6 million episodes were managed at outpatient clinics and 312,555 ... discharged";
  "every individual ... presented by a disease episode at the MOH outpatient clinics 3.0 times during 2025".
  9-1 "Total Outpatient Morbidity" 2025 = 8,029,972 (14,983 per 10,000): footnote @ - "Do not sum to 100% because
  Attendance due to Symptoms, Signs And Ill-Defined Conditions and Non-curative reasons not included". So 8.03 M is
  classified morbidity; 15.6 M is all episodes.
- Outpatient denominators (9-1..9-6): "#" male / female genital rows use the respective male / female population;
  "*" maternal causes and "Disorder related to pregnancy, child birth & puerperium" are per 10,000 women aged 15-49;
  "**" perinatal rows are per 10,000 MOH live births (sex-specific live births in 9-3/9-4); "^" per 10,000 women aged 45+
  is printed as a footnote in 9-4..9-6 but no row carries the "^" mark. Because of the mixed denominators the group rates
  do not add to the printed total rate (9-5 Total column: groups sum 18,140 vs printed 14,983).
- Inpatient (9-11..9-18): "*" maternal per 10,000 women 15-49; "**"/"@" perinatal per 10,000 MOH live births; male/female
  genital rows on sex-specific population. 9-11 "@": percentages do not sum to 100% because normal deliveries and
  non-curative discharges are excluded. 9-13/9-14 "#": "Total include discharges due to Single & Multiple Vaginal
  deliveries" - these are in the TOTAL row but in no ICD chapter row.
- "Muscat" column in 14-column tables (9-14, 9-15, 9-25, 9-29..9-32) excludes Royal and Khoula hospitals, which have their
  own columns (9-33: "Total (without Royal & Khoula Hospitals)" = 12,737 = Muscat column total of 9-14).
- 9-19 second age band is printed "7 Days - 364 Days (Late Neonates)".
- 9-24: for 1995, 1990, 1985 the report merges "Under 7 Days" + "7-28 Days" into one cell and "45-59" + "60 & above" into
  one cell; these are stored as separate age_group labels.
- 9-39: Muscat / "Accidents RTA" is printed "-".
- 9-41: shaded cells are empty in the report (stored empty, not zero). "Inside Oman#" starts 2022.

## Source defects recorded as printed (not corrected)
- 9-1: in the 2025 and 2024 "% of total" columns the values from row 12 (Urinary) down to Perinatal do not correspond to
  the rates beside them (e.g. Urinary 281 per 10,000 shown as 0.1%, Injuries 466 as 1.1%, Perinatal as 0.0%); the block
  looks shifted. 2020 "Nervous System & Mental" rate printed 3 with 1.40%.
- 9-3/9-4: the 4th respiratory sub-row label is printed only as "diseases" (Arabic: other respiratory diseases); stored
  under the 9-5 wording "Other disorders & symptoms of respiratory diseases".
- 9-3..9-6 implausible label/value pairs, printed consistently in English and Arabic: "Diseases of Appendix" 201 per
  10,000 outpatient (higher than diabetes 163), "Peptic ulcer, gastritis, duodenitis" 4, "Meningitis, encephalitis &
  myelitis" 49, "Infections of the kidney ... cystitis & urethritis" 2. The labels of these sub-rows probably do not
  describe the ICD blocks actually counted. Treat sub-row labels inside Digestive, Nervous/Mental and Urinary as unreliable.
- 9-4/9-5/9-6: "Diseases & Disorders of the Female Genital system" total 1030 while its sub-rows sum to 1234; in 9-6 the
  national value 1030 exceeds every governorate value (320-502). 9-5 perinatal group 2543 vs sub-rows 2432.
- 9-13: the "2024" column repeats the 2025 Total in 17 of 18 chapter rows (only XXI and the Total row differ), so 2024
  chapter values are not usable. Chapter XIX is labelled "IX". 2025 Total 313,803 here vs 312,554 (9-14) vs 312,555
  (9-11, 9-33, chapter text). Female total 182,266 here vs 181,002 in 9-33; male 131,537 vs 131,507.
- 9-14: chapter IX printed as "X". Sub-rows exceed chapter row by 2 (XIV national), 3 (XV national) and by 1 in 5
  governorate cells.
- 9-15: printed order of digestive sub-row labels is jaw, appendix, irritable bowel, other, hernia, but the values
  (1, 9, 4, 1, 18) follow the 9-14 order jaw, appendix, hernia, irritable bowel, other (counts 482, 4800, 2163, 652, 9393).
  Stored in the 9-14 order. TOTAL row has no Khoula / Royal values.
- 9-17/9-18: chapter XV cells for age 50-59 are printed "#DIV/0!". In 9-18 the row "Maternal disorders predominantly
  related to pregnancy & deliveries" (43, 0, 0, 2, 23, 25, 8, 0, 0) is inconsistent with the other XV rows, which repeat
  the female-population rates of 9-17.
- 9-20: English labels of three fall rows are in a different order from the Arabic labels. Stored by the Arabic labels,
  which agree with 9-23 (ladder & scaffolding 31, tree & cliff 64, different level - others 1147).
- 9-33: Muqshin Hospital has only three printed zeros (stored under discharges). Al Batinah North total discharges
  printed F 24,810 / M 14,564 vs hospital sums 24,854 / 14,566 (total 39,420 agrees). National discharges F 181,002 +
  M 131,507 = 312,509, printed total 312,555.
- 9-34 age-band totals vs 9-24/9-28: <7 days 254 vs 256; 20-59 years 870 vs 791; 60+ 2,607 vs 2,595.
- 9-19 age-band totals sum to 331,377, more than total discharges (312,555).
- 9-24: for 2015, 2010, 2005, 2000 the printed Total equals the age rows minus "Under 7 Days"; for 1995, 1990, 1985 it
  equals the age rows minus the merged under-28-days cell.
- 9-41: 2024 row components sum to 1,683, printed total 1,682.
- 9-38/9-39: "Accidents - Falls" is 0 in every cell.

## Reconciliation results (work/verify_results.txt)
Reconcile exactly with printed totals: 9-7, 9-8, 9-9 (rows, columns, male+female=both), 9-10, 9-20, 9-21, 9-22, 9-23,
9-35, 9-36, 9-37; 9-9 vs 9-10 and 9-20 vs 9-23 national totals; 9-13 male+female=total per chapter and 9-13 vs 9-14
chapter totals; 9-14 governorate columns sum to Total for every row; 9-25, 9-26, 9-27, 9-28 (rows and columns), 9-25 vs
9-28; 9-29, 9-30, 9-31 (Omani+Non-Omani, governorates, ages, male+female); 9-40 (rows and columns; 398 = 9-41 2025 total
1,869 minus 1,471 inside Oman); 9-41 all years except 2024; 9-24 for 2025 and 2020-2024; 9-3 sub-rows vs groups.
Do not reconcile (details above): 9-13 and 9-14 chapter rows vs TOTAL (difference = vaginal deliveries: 39,650 in 9-14,
40,899 in 9-13), 9-14 sub-rows in 7 cells, 9-4/9-5 female genital and perinatal groups, 9-24 totals up to 2015, 9-33
Al Batinah North and national sex split, 9-34 and 9-19 band totals, 9-41 year 2024.
Not checkable (rates or percentages only): 9-1, 9-2, 9-6, 9-11, 9-12, 9-15..9-18, 9-32.

## Not in this chapter
No table gives morbidity by clinical specialty, by facility level (health centre / polyclinic / hospital), new vs repeat
visits, or by nationality for outpatients. No disease-specific NCD registry tables (diabetes, hypertension, CKD, cancer,
mental health, sickle cell, thalassaemia) - these conditions appear only as rows of the morbidity tables above.

## Checker corrections (independent verification against the PDF page images, 2026-12-12)

Method: every table page (PDF 428, 430-447, 449-453, 455-457, 460-477, 479-485, 487-489, 491-492, 494-501) was read as a
page image and compared with a pivot of the CSV (column headers, row order, and cell values; whole tables for the small
ones, row-by-row scans for the wide ones). In addition (a) the multiset of all numeric values per PDF page in the CSVs was
compared with the numbers in the page text layer: no CSV value is absent from its page and the only page numbers not in
the CSVs are header/footer tokens (years, age-band limits, row numbering, page numbers, "10,000"); (b) row totals, column
totals, male+female=both and Omani+Non-Omani=all were recomputed independently for 9-7..9-10, 9-14 (columns), 9-20..9-23,
9-25..9-31, 9-33, 9-35..9-41; results agree with the extractor's reconciliation section. Column assignment (governorate
order, Omani / Non-Omani, male / female, rate vs % vs count) was found correct in every file. No digit errors were found.

### Changes made to CSV files
1. `t9-15_ip_morbidity_rate_by_cause_governorate_2025.csv` (PDF 457): in the TOTAL row the value 531 was stored under
   "Khoula Hospital". In the PDF it is one merged cell spanning the Muscat, Khoula Hospital and Royal Hospital columns
   (checked on a 200-dpi crop) and equals the whole-governorate Muscat rate of Table 9-12 (531). The Khoula cell is now
   empty and a row with governorate_or_hospital = "Muscat governorate incl. Royal & Khoula hospitals (merged cell)" = 531
   was added. File now has 1009 data rows (was 1008); tables_index.csv updated.
2. `t9-19_ip_leading_causes_by_age_group_2025.csv`: two condition labels contained text from the age-band heading:
   "1 To 4 Years 4 Tonsillitis, pharyngitis" -> "Tonsillitis, pharyngitis" (PDF 466);
   "From 15 To 49 Years - Female - 49 15 Maternal Care after Cesarian section" -> "Maternal Care after Cesarian section"
   (PDF 467). Values unchanged.
3. `t9-39_deaths_on_arrival_by_governorate_2025.csv`: column label "Muscat" renamed to
   "Muscat (excl. Royal & Khoula hospitals)" (12 rows), the label used in the other 14-column files. The printed header is
   "Muscat Governorate", but the 13 columns sum to the Total only if Khoula (23) and Royal (132) are separate from it
   (e.g. Omani 2,694), so the column excludes them. Values unchanged.

### Additional source defects found by the checker (CSV values left as printed)
- 9-11 (PDF 447): "Injuries and Poisoning" % of discharges is printed 24.5% for both 2025 and 2024 against rates of 25
  and 27 per 10,000 (about 4.3-4.6% would be consistent with the other years, 4.1%-9.0%). Do not use these two cells.
  Total discharges 2020 is printed 256,635 here and 256,612 in 9-13.
- 9-12 (PDF 449): the "Congenital Anomalies" row repeats the governorate values of the "Diseases of Skin & Subcutaneous
  tissue" row (13, 12, 7, 5, 10, 5, 6, 8, 18, 9, 5); only the national value differs (9 vs 7). Table 9-15 chapter XVII
  gives the congenital rates by governorate (0, 4, 9, 3, 6, 4, 4, 1, 2, 5; Muscat 2, Khoula 7, Royal 12); use 9-15.
- Small printed inconsistencies between tables for the same quantity: national inpatient total rate 583 (9-11, 9-12,
  9-15) vs 586 (9-18); perinatal 1857 (9-11, 9-12) vs 1856 (9-15, 9-18).
- 9-19 (PDF 468), 60 years & above: the Arabic labels of the 4th and 5th rows are in the opposite order to the English
  ones (English: Malignant Neoplasms 2,071, Urinary Tract Infection 1,933; Arabic: urinary tract infection 2,071,
  malignant neoplasms 1,933). The CSV follows the English labels; which is right cannot be decided from the report.
- Chapter text (PDF 426) gives the communicable share of outpatient morbidity as "35.4%" in English; Table 9-1 and the
  Arabic text give 34.5%.

### Bilingual label conflicts (English label stored; Arabic label says something else)
The note above that implausible label/value pairs are "printed consistently in English and Arabic" holds for the
outpatient digestive and nervous rows but not for the following rows:
- Outpatient 9-3..9-6 and inpatient 9-14..9-18, urinary/genitourinary block: English "Infections of the kidney, renal
  pelvis, ureters, cystitis & urethritis" is "acute renal failure and chronic kidney disease" in Arabic; English
  "Glomerulonephritis, nephritis, nephrotic & renal failure" is "glomerular disease, nephritis and renal failure".
- Inpatient 9-14..9-18, digestive block: English "Diseases of jaw & oral cavity" is "diseases of oesophagus, stomach and
  duodenum" in Arabic; English "Irritable bowel and other functional intestinal disorders" is "diseases of anus and
  rectum" in Arabic. (In 9-15 the Arabic labels are in the 9-14 row order, which supports the extractor's re-ordering.)
- Inpatient 9-14..9-18, chapter XIX: English "Poisoning and Toxic Effects" is "effects of foreign body entering through
  natural orifice" in Arabic; English "Other Injuries" is "other wounds".
Treat these sub-rows as ambiguous when mapping to diagnoses.

### Denominator by row for the rate files (the `measure` column says rate_per_10000_population for every row)
- 9-1, 9-2, 9-5, 9-6 (both sexes): total population, except male genital rows (male population), female genital rows
  (female population), "Maternal Causes" / "Disorder related to pregnancy, child birth & puerperium" (women 15-49),
  perinatal rows (MOH live births).
- 9-3: male population; perinatal rows per MOH male live births. 9-4: female population; pregnancy row per women 15-49;
  perinatal rows per MOH female live births.
- 9-11, 9-12, 9-15, 9-18: total population, except chapter XV / maternal rows (women 15-49), chapter XVI / perinatal rows
  (MOH live births), male and female genital rows (sex-specific population). 9-16: male population, XVI per MOH male
  live births. 9-17: female population, XV per women 15-49, XVI per MOH female live births.
- 9-15 Khoula Hospital and Royal Hospital columns: the report does not state the denominator.
Rates on different denominators must not be added or ranked together.

### Not changed
All other files were found to match the PDF. The extractor's two departures from the printed English labels (9-15
digestive sub-row order; 9-20 fall rows stored by the Arabic labels) were checked against the Arabic labels and against
9-14 / 9-23 and are correct.
