# Chapter Three "Distribution of Health Services" - extraction notes

Source: /Users/massi/Synthea/data/raw/Annual_Report.pdf (MOH Annual Health Report 2025), PDF pages 70-120 (pages 121-123 are blank).
All tables: MOH institutions only (no SQUH, Armed Forces, ROP, Diwan, PDO, private). No nationality dimension (facilities/beds). Reference date 31 December 2025, except Table 3-1 (time series 1970-2025) and Tables 3-18..3-21 ("during 2025").
Method: digits from the PDF text layer (pdftotext -layout; -bbox word coordinates for Tables 3-15/3-16 column assignment); wilayat grouping, column order and blank cells confirmed on the page images. Nothing estimated; blank cells are empty in the CSVs.

## Files
| file | table | report page | PDF page | rows |
|---|---|---|---|---|
| table_3-1_development_since_1970.csv | 3-1 | 3-4 | 73 | 240 |
| table_3-2_institutions_by_governorate.csv | 3-2 | 3-5 | 74 | 144 |
| institutions_tables_3-3_to_3-13.csv | 3-3..3-13 | 3-7..3-35 | 76,77,80,81,84,86,88,89,92,93,96,98,100,102,104 | 273 |
| table_3-14_beds_by_broad_specialty_governorate.csv | 3-14 | 3-37 | 106 | 89 |
| table_3-15_beds_by_specialty_governorate_hospitals.csv | 3-15 | 3-39, 3-40 | 108-109 | 184 |
| table_3-16_beds_by_specialty_wilayat_hospitals.csv | 3-16 | 3-41 | 110 | 29 |
| table_3-17_beds_by_specialty_local_hospitals.csv | 3-17 | 3-43 | 112 | 99 |
| hospital_beds_by_specialty_all_hospitals.csv | 3-15+3-16+3-17 stacked (54 hospitals, sums to 5289) | | 108-112 | 312 |
| tables_3-18_to_3-21_transitional_beds.csv | 3-18..3-21 | 3-44..3-47 | 113-116 | 408 |
| table_3-22_other_health_facilities.csv | 3-22 | 3-48..3-51 | 117-120 | 65 |
| comparison_with_moh_hospitals_csv.csv | report vs data/reference/moh_hospitals.csv | | | 69 |
| reconciliation_checks.csv | every sum check run (436) | | | 436 |
| work/ | inst.txt (hand transcription source), build.py (generator + checks), bbox dumps | | | |

Not extracted: Figures 3-1..3-14 (maps and their keys on PDF 78-79, 82-83, 85, 87, 90-91, 94-95, 97, 99, 101, 103, 105; pie charts 107, 111). Map keys repeat the institution lists with other spellings and, for Dhofar, a stale label ("Muqshin Health Center (with beds)").

## Definitions from the report (PDF 70-72) that affect interpretation
- Governorate Hospital: secondary and tertiary care for the health governorate; referral hospital for critical cases from other hospitals and health centres of the governorate. Governorate hospitals of Muscat (Royal, Al-Nahdha, Khoula, Al Masarra) act as national referral hospitals.
- Wilayat Hospital: primary and secondary care for the wilayat and nearby wilayats.
- Local Hospital: small hospital giving primary health care to nearby villages plus inpatient care/observation.
- Health Center: primary care. Health Center with Beds: primary care plus maternity and/or observation beds and a delivery suite. Extended Health Center (Arabic "mujamma sihhi", elsewhere "polyclinic"): primary care plus some specialised outpatient clinics, no inpatient services.
- Table 3-2 footnote #: Muscat Taafi Center (addiction treatment and rehabilitation, opened 2025, 170 beds) is counted as a Governorate Hospital (15 = 4 national referral + Taafi + 10 governorate).
- Institution list service codes: D maternity beds, R radiological procedures, L laboratory facilities, S psychiatric clinic (S appears only in Ad Dakhliyah and Al Batinah North). A blank services cell is transcribed as blank, not as "none".
- Table 3-14 footnotes: Medical beds include ICU and CCU; Surgical beds include paediatric surgery; General beds are "used according to case admitted, usually in local hospitals; in Governorate and Wilayat hospitals they include VIP and Private beds".
- Table 3-15 footnote: renal dialysis unit and day care beds are not counted in bed capacity. Table 3-22 "No. of beds" for dialysis are therefore outside the 5289.
- Tables 3-18/3-19: Royal Hospital not available at time of reporting. Tables 3-18/3-21: Al Batinah South available for Ar Rustaq hospital only (4 local hospitals blank).
- Table 3-1: 1985 definitions (dispensaries renamed health centres; mini health centres and health centres renamed hospitals). Hospital counts for 1980, 1975, 1970 are blank.

## Coding decisions (mine, not the report's)
- `type` is taken from the descriptor printed with each name; `national_referral_governorate_hospital` = printed "(National / Governorate Hospital)"; Taafi coded `governorate_hospital_addiction_centre`.
- `wilayat_as_printed` is the report's grouping cell, spelling unchanged (e.g. "Al Mazuynah", "Madaha", "Muhut", "Sinaw", "AL Jabal Alakhdar"). The report places Al Masarra Hospital and Muscat Taafi Center under Al Amrat, and Khawlah/An Nahdah/Ar Rahmah under Mutrah.
- One Ad Dakhliyah health centre (Bahla, opened 2025) has no English name; the Arabic reads Sayh Al Maashi Health Center. Kept in brackets.
- Table 3-15: one merged cell (67) spans General/Plastic/Hand Surgery for Khawlah, and one merged row total (384) spans the same three rows. Stored as "General + Plastic + Hand Surgery (merged cell)". Table 3-16: Samail's 6 is a merged VIP & Private + Isolation cell.
- Table 3-15 hospital "Muscat Taafi center" has no English header on the continuation page (PDF 109); identified by column position and total 170.

## Reconciliation (reconciliation_checks.csv: 424 OK, 11 MISMATCH, 1 INFO)
Reconcile:
- Table 3-2: all column sums, hospitals = gov + wilayat + local, HC total = without + with beds + extended, institutions = hospitals + centres.
- Institution lists vs Table 3-2: 273 institutions; counts by type and hospital beds agree for all 11 governorates except the Ad Dakhliyah item below. Health-centre beds (52 in 45 centres) agree.
- Table 3-1: EHC + HC with beds + HC without beds = total for all 20 years.
- Table 3-14: row and column sums; totals equal Table 3-2 hospital beds.
- Table 3-15: all 15 hospital column totals equal the sum of their cells and equal the bed counts in Tables 3-3..3-13; grand total 4239.
- Table 3-16: all row and column totals; 420. Table 3-17: all rows and columns; 630; 33 hospitals. 4239 + 420 + 630 = 5289.
- Table 3-14 national totals are reproduced exactly from the hospital-level cells with this mapping: Medical 1959 = governorate Medicine block + ICU + CCU + wilayat Medicine + local "General Beds"; Surgical 1180 = governorate + wilayat Surgery; Pediatric 1006; Gyn & Obs 936; General 208 = governorate + wilayat Miscellaneous (VIP/Private, Isolation, Special Nursing Ward). Local-hospital "General Beds" (380) are therefore inside "Medical", not "General", in Table 3-14.
- Tables 3-18, 3-19: all row and column totals.

Do not reconcile (values transcribed as printed):
1. Ad Dakhliyah: the list labels two centres "(with beds)" (Jabal Al Kaur HC, Al Hamra HC, both with D service) but prints no bed count; Table 3-2 counts 0 health centres with beds and 24 without. List gives 22 + 2.
2. Table 3-15 printed row totals vs cell sums: Medicine General 586 vs 588; Psychiatry 205 vs 203; Surgery General+Plastic+Hand 384 vs 386; Dental 16 vs 14. Offsets cancel, so the grand total and every hospital total hold. Cells are the safer values.
3. Table 3-20: Sinaw column sums to 78 (printed 80); Al Mazyonah to 49 (printed 42); row totals sum to 345 (printed grand total 340).
4. Table 3-21: Wadi Bani Khalid components sum to 38 (printed 35); grand-total row components sum to 840 (printed 837). Column totals agree with the cells.
5. Shinas Extended Health Center is printed with 8 beds and D service although extended centres are defined as having no inpatient service; the 8 beds are in neither the hospital beds (560) nor health-centre beds (0) of Al Batinah North.
6. Table 3-22: Bahla EHC dialysis 19 beds vs "20 Beds" in the Table 3-7 remark. English lists "Renal Dialysis Unit, Saham EHC" twice (18 and 16 beds, both 2025); the Arabic of the second row reads Al Khaburah EHC.
7. Thumrayt Hospital: 2 beds (remark "Converted to Local hospital by 2024") - consistent across Tables 3-4, 3-17 and the Dhofar total, so it is what the report says.
INFO: Table 3-18 total 6575 transitional beds vs 3401 in hospital tables 3-19..3-21; the remaining 3174 (health centres etc.) are not broken down.

## Comparison with data/reference/moh_hospitals.csv (44 rows) - see comparison_with_moh_hospitals_csv.csv
- 29 reference rows match a report hospital by name; bed counts differ in 27 of 29 (equal only for Adam 30 and Daba 40). Largest: Royal 630 vs 748, Sur 300 vs 184, Ibra 250 vs 190, Ar Rustaq 280 vs 217, Al Buraimi 200 vs 144, Ibri 300 vs 249, Sohar 520 vs 469, Sinaw 40 vs 89, Thumrait 30 vs 2.
- 11 reference "hospitals" are not hospitals in the report: Shinas, Al Khaburah, As Suwayq, Liwa, Barka, Al Musanaah (extended health centres), Nakhal and Al Hamra (health centres with beds), Al Mudaybi (health centre), As Seeb and Al Amrat (only centres of that name). The pairing to the same-named centre is mine.
- 4 reference rows absent from Chapter 3: Sultan Qaboos University Hospital and Royal Oman Police Hospital (non-MOH, out of scope of the chapter), Ibn Sina Hospital, Salalah Mother and Child Hospital (no such MOH institution listed).
- 25 report hospitals missing from the reference: Muscat Taafi Center, Ar Rahmah, Al Mazyunah (wilayat hospital) and 22 local hospitals (Madinat Al Haqq, Tawi Atayr, Rakhyut, Muqshin, Shalim, Sadah, Bukha, Wadi Al Jizzi, Al Jabal Al Akhdar, Wadi Hibi, Wadi As Sarami, Wadi Al Hawasinah, Wadi Bani Ghafir, Wadi Al Haymli, Wadi Bani Kharus, Wadi Mistal, Jaalan Bani Bu Hasan, Samad Ash Shan, Bidiyah, Wadi Bani Khalid, Wadi Dama Wa At Taiyin, Al Jazir).
- Level mismatches: reference "secondary" for governorate hospitals Khasab and Haima; reference "secondary" for 10 local hospitals (Qurayyat, Izki, Adam, Taqah, Mirbat, Thumrait, Masirah, Yanqul, Daba, Ad Duqm), which the report defines as primary care with inpatient beds and which have only General/Paediatric/Gyn-Obs beds. Wilayat: Al Nahdha (reference Muscat, report Mutrah), Al Masarra (reference Bawshar, report Al Amrat).

## Not determinable from this chapter
Outpatient specialty clinics per hospital or extended health centre (only scattered remarks and the S flag), staffing, visits, referral flows, non-MOH providers, which specialties sit inside wilayat "Other Surgeries", and the split of Khawlah's 67 general/plastic/hand surgery beds.

## Checker corrections
Independent check of every CSV against the PDF page images (PDF 73, 74, 76-77, 80-81, 84, 86, 88-89, 92-93, 96, 98, 100, 102, 104, 106, 108-110, 112-120) and the text layer.

Result: no CSV cell was changed. No transcription, column-shift or header-assignment error found.

What was checked:
- Table 3-1: all 240 cells against the image; EHC + HC with beds + HC without beds = total for all 20 years.
- Table 3-2: all 144 cells; all column sums and row identities.
- Tables 3-3..3-13: all 273 rows (name, wilayat group, type, beds, services, opening year, renewal year, remarks) against the images; D/R/L/S flag columns re-derived from services_as_printed (0 mismatches); counts by type and hospital beds per governorate re-derived and compared with Table 3-2.
- Table 3-14: all 89 cells; row and column sums; percentages recomputed from beds.
- Table 3-15: all 184 non-blank cells against the images (column order Hayma ... Royal confirmed on both pages); all 15 column totals; all row totals.
- Table 3-16: all 29 cells; Table 3-17: all 99 cells; stacked file is identical to 3-15 + 3-16 + 3-17 (312 rows, 5289 beds).
- Cross-check not run by the extractor: Table 3-14 is reproduced exactly for each of the 11 governorates x 5 broad specialties (55 cells) from the hospital-level cells of 3-15/3-16/3-17 using the mapping in the Reconciliation section. This independently confirms the hospital and specialty-group assignment of the bed tables.
- Tables 3-18..3-21: all 408 cells (3-21 column order is mirrored relative to 3-18..3-20 in the report: total, other, theatre, labour, A&E, OPD; the CSV assigns them correctly). The mismatches listed above (3-20 Sinaw 78 vs 80, Al Mazyonah 49 vs 42, rows 345 vs 340; 3-21 Wadi Bani Khalid 38 vs 35, total row 840 vs 837) are in the report as printed.
- Table 3-22: all 65 rows; dialysis beds sum 528 (not printed in the report).
- comparison_with_moh_hospitals_csv.csv: all 44 reference rows match data/reference/moh_hospitals.csv; all 54 report hospitals present; report-side values equal the institutions file.
- reconciliation_checks.csv: the 11 MISMATCH rows and a sample of 45 OK rows recomputed; all agree.
- pdf_page -> report_page mapping (report page = PDF page - 69) holds in every file.

Corrections to statements made outside the CSVs (extractor summary), not to the data:
1. CDC medical fitness examination centres marked "closed" in Table 3-22 (PDF 120): 5, not 6 (Rusayal, Bahla, Saham, Al Mudhayabi, Yankul). The CSV has 5.
2. Blood banks (PDF 119): the 13 are the Central Blood Bank (Bowshar) + 9 of the 10 governorate hospitals outside Muscat (all but Hayma) + Dibba, Jaalan Bani Bu Ali, Masirah. No Muscat hospital (Royal, Khawlah, An Nahdah, Al Masarra) has its own blood bank row.

Cautions for use (report as printed, verified on the images):
- Services column prints only "D" for Samail Hospital (wilayat, 93 beds), Izki Hospital and Bidiyah Hospital, and is blank for South Al Azaiba EHC and Saham EHC. Read literally, these have no laboratory/radiology flag. Do not treat a missing R/L flag at a hospital or EHC as evidence of absence without another source; the flag is safer for health centres.
- Chapter text (PDF 70) states that in early 1970 there were 2 hospitals with 12 beds and 10 clinics; Table 3-1 leaves the 1970 hospital count blank and gives 19 health centres without beds under the 1985 definitions.
- Printed row totals of Tables 3-15/3-16/3-17 are not stored as rows in the bed CSVs (cells only); the printed totals are in reconciliation_checks.csv.
