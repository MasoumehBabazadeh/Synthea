# Chapter Seven, Table 7-21 to end of chapter - extraction notes

Source: Oman MOH Annual Health Report 2025, `/Users/massi/Synthea/data/raw/Annual_Report.pdf`, PDF pages 245-295 (report page labels 7-38 to 7-88).
All tables in this section: **MOH institutions only**, year **2025** unless a year column is given, **all nationalities** (no Omani/non-Omani split except blood donors, Table 7-43).
Method: values parsed from the pdftotext layout text; column assignment by character position for sparse tables (7-21 partial rows, 7-24, 7-26, 7-27); page images viewed for pp. 252, 256, 260, 261, 281, 290, 291, 293, 294, 295. `extract_script.py` regenerates every CSV; `reconciliation_checks.tsv` holds all 647 arithmetic checks (629 OK, 18 mismatches, all listed below and all present in the printed report, not transcription errors as far as could be verified).

## Files

| file | table | title (as printed) | report page | PDF page | rows |
|---|---|---|---|---|---|
| t7-21_haemodialysis_by_unit_month.csv | 7-21 | Renal Dialysis in Ministry of Health Institutions during 2025 | 7-38..7-41 | 245-248 | 2145 |
| t7-22_peritoneal_dialysis_monthly.csv | 7-22 | Number of Peritoneal Dialysis (PD) patients during 2025 | 7-43 | 250 | 102 |
| t7-23_peritoneal_dialysis_by_governorate.csv | 7-23 | Number of PD patients by governorate in 2025 | 7-44 | 251 | 52 |
| t7-24_bed_capacity_occupancy_by_hospital_2010_2025.csv | 7-24 | Bed Capacity & Bed Occupancy Rate since 2010 in MOH Hospitals (2010, 2015, 2020-2025) | 7-45..7-47 | 252-254 | 536 |
| t7-25_inpatient_utilisation_by_hospital.csv | 7-25 | MOH Hospital Inpatient Services Utilization Statistics during 2025 | 7-49..7-51 | 256-258 | 852 |
| t7-26_27_bed_occupancy_by_specialty_hospital.csv | 7-26, 7-27 | Bed Occupancy Rate according to the Specialty in MOH Regional / Wilayat Hospitals for 2025 | 7-53, 7-54 | 260, 261 | 768 |
| t7-28_33_deliveries.csv | 7-28..7-33 | Deliveries in MOH institutions by governorate / month / institution type / governorate hospital / wilayat hospital / governorate x type | 7-55..7-63 | 262-270 | 915 |
| t7-34_38_surgical_procedures_by_specialty.csv | 7-34..7-38 | Surgical procedures (inside OT) by specialty and sex; by governorate; by institution type; by governorate hospital; by wilayat hospital | 7-65..7-71 | 272-278 | 1303 |
| t7-39_radiology_by_modality.csv | 7-39 | Radiological Procedures performed by Radiological Departments of MOH Institutions | 7-74 | 281 | 50 |
| t7-40_41_radiology_by_governorate_and_institution_type.csv | 7-40, 7-41 | Radiological procedures by governorate; by type of health institution | 7-75, 7-77 | 282, 284 | 156 |
| t7-42_45_blood_donation_totals.csv | 7-42..7-45 | Blood donors (totals only, as instructed) | 7-78..7-82 | 285-289 | 87 |
| t7-46_47_sick_leave.csv | 7-46, 7-47 | Total leave in MOH institutions 2021-2025; sick-leave certificates per 100 OPD visits by governorate | 7-83, 7-84 | 290, 291 | 100 |
| t7-48_referrals_by_destination_governorate_sex_urgency.csv | 7-48 | Total Referrals in MOH Institutions according to (Referral to Governorates) during 2025 | 7-86 | 293 | 108 |
| fig7-12_referrals_top_departments_and_hospitals.csv | Figure 7-12 | Total OPD Appointments & Referral Data: "Top 10 Departments referral To during 2025" and "Total Referral To Regional Hospital During 2025" | 7-87 | 294 | 24 |
| fig7-13_opd_new_visit_wait_weeks_by_hospital_quarter.csv | Figure 7-13 | OPD Appointment by weeks (average waiting time of Outpatient - New Visit) 2024 & 2025 | 7-88 | 295 | 112 |

## What the report does NOT contain in this section (asked for, absent)

- **Referrals by specialty in table form, and referrals by source ("from") institution/level**: not present. Table 7-48 has only destination governorate x sex x urgency (Urgent / Routine / Emergency). The only specialty information is the top-10 bar chart in Figure 7-12 (values labelled to 0.1 thousand). No referral rate per visit is printed.
- **OPD appointment waiting time by specialty**: not present. Figure 7-13 gives it by hospital and quarter only, as an unlabelled line chart.
- **Inpatient discharges / admissions / patient-days / ALOS by specialty**: not present. Table 7-25 is by hospital only; the only specialty-level inpatient data are occupancy percentages (7-26, 7-27). No bed counts by specialty in this section.
- Admissions are not reported separately; only "Discharges (incl. deaths)".
- Sick leave by diagnosis or specialty: not present (Figures 7-10 and 7-11 are unlabelled charts; not transcribed).

## Definitions and footnotes that affect interpretation

- **Table number of the dialysis table**: first page's English title is printed "Table 7-20" (PDF p.245), the Arabic title and all continuation pages and the chapter text say 7-21. Recorded as 7-21.
- 7-21: first numeric column is "Status as on 31/12"; for sessions it is the annual total (sum of months, verified for all 33 units), for devices/beds/patients it equals the December value. `patients_treated` is a monthly census, not a count of unique patients per year. Chapter text: 2,842 patients registered at end 2025, 11.8 sessions per patient per month. Blank months are blank in the report: Saham Hospital has no Jan-Feb values (starts March), AlKhaboura Renal Medicine Unit has December only, Mahaut HC has no patients/sessions for July and August.
- 7-22: PD census 281 at start of January, 301 at end of December; 102 new, 82 dropped out (34 died, 16 transplanted, 32 shifted to haemodialysis, 0 recovered/other) [corrected by checker - see Checker corrections]. Row identity start - dropped + new = end holds for every month.
- 7-23: PD "Not available" in Musandam, South Ash Sharqiyah and Al Wusta. APD = automated PD, CAPD = continuous ambulatory PD.
- 7-24 footnote: "The number of beds in Sur Hospital decrease due to removed a number of inpatient beds from inpatient wards to the day care and physiotherapy wards". Royal, Khawlah, An-Nahdah, Al Masarra and Muscat Taafi Center are printed above the "Muscat Governorate" heading; the Muscat "Total" row covers only Ar-Rahmah + Qurayyat for 2022-2025. An unlabelled row "0 / 0.0%" is printed for 2025 in Al Batinah North between Wadi Hibi and Total (by position it corresponds to As Suwaiq Hospital of Table 7-25, which has 0 beds; inferred, not printed).
- 7-25 footnotes: "* Ar Rahma is a chest, TB & Geriatric Care Hospital & Al Masarra Hospital is Psychiatric hospital, hence the mean length of stay is high"; "** Absence of bed number in day care due to use or borrowing of bed from hospital department". Column order verified on the page image: Day Care Bed, Day Care Patient, Bed Turnover Rate, Turn Over Interval (days), Mean Length of Stay (days), Total length of stay (= patient-days), Bed Occupancy Rate %, Average No. of Inpatients per Day, Discharges Total / Female / Male, Hospital Bed Capacity. Blank day-care cells are left empty. Bahla Hospital and the "Wilayat Hospital" summary row have day-care patients (323) but no day-care beds.
- 7-25 `hospital_level_inferred`: the report prints level totals (Tertiary Care, Regional Referral, Wilayat, Local) but does not tag each hospital. The assignment in the CSV was inferred and then **verified**: with Tertiary = Royal, Khawlah, An Nahdah, Al Masarra, Muscat Taafi Center; Regional Referral = Sultan Qaboos, Khasab, Al Buraymi, Nizwa, Sohar, Al Rustaq, Sur, Ibra, Ibri, Hayma; Wilayat = Samail, Bahla, Saham, Jaalan Bani Bu Ali, Sinaw, Al Mazyunah, As Suwaiq; Local = all others, the sums of beds, discharges (total, female, male), patient-days and day-care patients/beds reproduce all four printed level totals exactly.
- 7-26 footnote: "IF B.O.R more than 100% that means all beds in the department are occupied [using] bed from other department" (values are capped at 100.0%). Empty cell = specialty has no beds / not reported in that hospital; 0.0% is printed where shown. Values 62% (Medicine) and 47% (Surgery) for An Nahdah, and 59.8% (Pediatrics) for Al Mazyonah in 7-27, are printed on the section heading rows. Under "Surgery" the row "Pediatrics" is paediatric surgery (Arabic label). One Khawlah value (90.0%) sits on a row without an English label below "Burns Unit". In 7-27 Samail has a single "22.3%*" spanning VIP & Private and Isolation (no footnote text); Al Mazyonah VIP is printed "0.0.%".
- 7-28..7-33: total deliveries = caesarean + assisted vaginal + spontaneous vaginal (verified on every row). "% assisted" is given both over total deliveries and over vaginal deliveries. "Governorate Hospitals" here = tertiary + regional referral hospitals.
- 7-34..7-38: procedures performed inside operating theatres only. 7-34 calls the cardiology column "Respiratory & Cardiovascular system". 7-38 footnote: "ENT section has newly created in Samail Hospital 2024". Surgery is done only in governorate hospitals (96.7%) and four wilayat hospitals (3.3%); none in local hospitals or health centres.
- 7-39/7-41 footnote: "Radiological procedures does not included ECG". "Tomography" (special non-contrast) is blank in the report. "Operation Theatre & Mobile" in 7-40/7-41 = OT procedures 16,408 + mobile 88,210 = 104,618.
- 7-43/7-44/7-45 footnote: all donors in Muscat go to the Central Blood Bank, Bawshar. 7-44 attendance includes donors and donors deferred pre-donation (84,805 + 18,414 = 103,219).
- 7-46: sick-leave certificates and days; figure captions say "without maternity leave". Health Centers 2025 value (1.5) is printed displaced in its cell (image checked).
- 7-48: "Referral to Governorates" = governorate of the receiving institution. Urgency classes: Urgent, Routine, Emergency. Male columns precede female (image checked).
- Figure 7-12: values are the bar data labels (thousands, 1 decimal), read from the figure image; bar-to-department assignment follows the colour legend (checked at 170 dpi). The 14 hospitals sum to about 759.9k of the 1,316,415 referrals in 7-48; destinations of the remainder are not given. Top-10 departments sum to about 987.1k.
- Figure 7-13: **the report prints no numbers**. The CSV values were computed from the vector coordinates of each line in the PDF (pdftocairo SVG), calibrated on the 0 and 2-week gridlines; series order and colours match the legend one-to-one. Treat as chart-derived, precision about 0.05 week.

## Reconciliation results

Reconciles exactly: 7-21 (annual sessions = sum of months for every unit; National = sum of units for devices, beds, patients, sessions, every month); 7-22; 7-23; 7-24 for 2025, 2024, 2023, 2022, 2015 (governorate and national totals); 7-25 level totals and national totals; 7-28, 7-29, 7-31, 7-32, 7-33 internal totals; 7-34 to 7-38 (row totals, male+female, governorate/hospital sums, cross-table agreement 7-34 = 7-35 = 7-36 = 7-37 + 7-38); 7-39 sub-totals and grand total; 7-40; 7-41; 7-44; 7-46 (days / certificates = printed average); 7-48 (male + female, urgency sums, governorate sums, all columns).

Do not reconcile (as printed):
1. 7-24 Muscat "Total": 2021 = 394, 2020 = 413, 2015 = 414, 2010 = 286, while the two listed hospitals sum to 52-55 (scope of the row changed between years).
2. 7-24 National total 2021 (5166 vs 4964 summed), 2020 (5262 vs 5060), 2010 (4692 vs 4686); Adh Dhahirah 2010 total 260 vs 254.
3. 7-25 Al Batinah North total: female 24,810 + male 14,564 = 39,374, but total discharges printed 39,420; hospital rows sum to F 24,854 / M 14,566 (the As Suwaiq row, 46 discharges, is missing from the sex split of the total).
4. 7-25 Dhofar total occupancy 53.5% vs 54.2% for the same row in 7-24; Sur Hospital 62.6% (7-25, 7-26) vs 63.2% (7-24); Ash Sharqiyah South 64.2% (7-25) vs 54.0% (7-24).
5. 7-25 Ibra Hospital is the only large hospital with male discharges (14,651) exceeding female (10,321); possible column swap in the report, left as printed.
6. Chapter text says "about 313,798 thousand patients were discharged ... average inpatients per day 3,056 ... occupancy 59.8%"; Table 7-25 prints 312,555, 3,092 and 60.5%.
7. 7-30 vs 7-33: Extended Health Centres 160 (7-30) vs 161 (sum in 7-33); Health Centres 59 vs 58.
8. 7-43: the 10 governorate columns sum to 84,636 (Omani 69,961; non-Omani 14,675) but the Total column prints 84,805 (70,064; 14,741); Al Wusta has no column (difference 169).
9. 7-45: post-donation deferral categories sum to 2,417 vs printed total 2,378.
10. 7-47 Total 2025 is over-printed ("9.29.2"); read as 9.2 (image checked).

## Checker corrections

Independent check against the page images (PDF pp. 245-248, 250-258, 260-270, 272-278, 281-291, 293-295). Every file was compared with the image, not only the text layer. Three corrections were made; `extract_script.py` and `reconciliation_checks.tsv` were patched to match (the script was patched but NOT re-run by the checker).

1. **t7-22_peritoneal_dialysis_monthly.csv - drop-out reason columns were mislabelled (39 cells: 12 months + Total x 3 measures).** The printed column order, identical in the English and Arabic headers and in the text layer, is Total | Recovered/Other reason | **Died | Transplant | Shifted to Hemodialysis**. The extractor had labelled the three columns shifted / died / transplant. Values were not changed, only the `measure` labels were rotated: old `dropped_shifted_to_haemodialysis` -> `dropped_died`; old `dropped_died` -> `dropped_transplant`; old `dropped_transplant` -> `dropped_shifted_to_haemodialysis`. Correct 2025 totals: **died 34, transplanted 16, shifted to haemodialysis 32** (not 34 shifted / 16 died / 32 transplanted). The sum check (82) could not detect this.
2. **t7-26_27_bed_occupancy_by_specialty_hospital.csv - Khawlah, Surgery / Hand Surgery** was blank. On the page image the Khawlah "100.0%" is a single merged cell spanning the "Plastic & Burns" and "Hand Surgery" rows, so Hand Surgery has beds at Khawlah (consistent with Table 7-37, where Khawlah does all 2,323 hand operations). The Hand Surgery row now carries 100.0 with an explanatory `as_printed`.
3. **t7-34_38_surgical_procedures_by_specialty.csv - Table 7-36 "Percentage of Grand Total" row was missing** (13 rows added, file now 1,303 rows; `unit` starts with "Percentage of Grand Total"; values are percentages: Total 100, Others 2.92, ENT 12.08, Plastic 3.56, Hand 2.28, Orthopedics 12.09, ObGyn 23.37, Urinary & genital 2.28, Digestive 1.49, Cardiology 2.09, Dental 3.13, Ophthalmology 10.49, General surgery 24.21). Exclude that `unit` when summing counts.

Checked and found correct (no change): 7-48 (all 108 cells; male block precedes female block; urgency columns Emergency / Routine / Urgent as printed); Figure 7-12 (all 24 labels); Figure 7-13 (all 14 series compared visually with the chart at about +/-0.2 week; series-to-hospital assignment agrees with line colours and end-points, but the numbers remain chart-derived); 7-21 (about 600 cells across all four pages incl. the blank Saham / Al Khaboura / Mahaut cells and the National block; month order Dec..Jan left to right confirmed); 7-23 (all); 7-24 (all hospital rows and totals on the three pages); 7-25 (all hospital rows, governorate totals, level totals; column order confirmed on image, Female precedes Male; inferred level assignment re-summed and reproduces all four printed level totals); 7-26 / 7-27 (every non-blank cell at 200 dpi; column assignment correct apart from item 2); 7-28 to 7-33 (all rows of 7-28 to 7-32, about half of 7-33); 7-34 to 7-38 (7-34, 7-36, 7-38 fully; 7-35 and 7-37 about half the rows plus all totals); 7-39 (all); 7-40 / 7-41 (all); 7-42 to 7-45 (all transcribed totals); 7-46 / 7-47 (all).

Additional interpretation notes from the check:
- 7-23 lists nine rows but eight hospitals (Royal Hospital appears as Adult and Pediatric); 50+26+6+21+80+32+27+7+52 = 301.
- 7-26: the unlabelled Khawlah 90.0% row carries the Arabic label for a respiratory intensive care unit.
- 7-46: the English row "Polyclinics" has the Arabic label used elsewhere in the chapter for Extended Health Centres; treat as the same institution type (inferred from the Arabic label, not stated in a footnote).
- 7-25 Ibra Hospital female 10,321 / male 14,651 is as printed (image confirmed).
