# Chapter 7 (outpatient part), Tables 7-1 to 7-20 - extraction notes

Source: Oman MOH Annual Health Report 2025, /Users/massi/Synthea/data/raw/Annual_Report.pdf, PDF pages 208-244 (report pages 7-1 to 7-37).
Method: digits taken from the pdftotext layer; column assignment checked against page images for PDF pages 211, 224, 226, 228-233, 237-241, 243, 244 (all tables with blank cells, wrapped labels or side-by-side layout). Tables 7-2..7-7 and 7-13..7-15 were not image-checked; they have no blank cells and pass all sum checks.
Nothing is estimated. `value_raw` is the printed string; `value` is the same number with separators stripped. Blank / "-" / "n.a" cells have empty `value` and a `note`.

## Files
See tables_index.csv for table number, title, report page, PDF page, year and coverage. All tables are MOH institutions only (no other government providers, no private sector), year 2025 (7-1 is a time series).

| file | tables | rows |
|---|---|---|
| t7-01_utilisation_indicators.csv | 7-1 | 290 |
| t7-02_04_opd_visits_by_institution_type_nationality_sex_age.csv | 7-2, 7-3, 7-4 | 690 |
| t7-05_07_opd_visits_by_governorate_nationality_sex_age.csv | 7-5, 7-6, 7-7 | 900 |
| t7-08_opd_visits_by_governorate_institution_type.csv | 7-8 | 84 |
| t7-09_opd_visits_by_clinic_type_governorate.csv | 7-9 | 120 |
| t7-10_12_phc_opd_visits_by_wilayat.csv | 7-10, 7-11, 7-12 | 900 |
| t7-13_15_secondary_tertiary_opd_visits_by_governorate.csv | 7-13, 7-14, 7-15 | 144 |
| t7-16_extended_health_centre_visits_by_specialty.csv | 7-16 | 417 |
| t7-17_governorate_hospital_opd_visits_by_specialty.csv | 7-17 | 432 |
| t7-18_wilayat_hospital_opd_visits_by_specialty.csv | 7-18 | 126 |
| t7-19_local_hospital_opd_visits_by_specialty.csv | 7-19 | 330 |
| t7-20_health_centre_opd_visits_by_clinic_type_governorate.csv | 7-20 | 96 |
| tables_index.csv | metadata for all 20 tables | 20 |

Figures 7-1 (PDF 225), 7-2 (PDF 227) and 7-3 (PDF 242) are charts of the same data and were not extracted. Figure 7-2 labels: Dental 3%, Child health/immunization/paediatric 10.7%, Birth spacing 0.7%, Ante & post-natal 3.9%, Gynaecology 2.0%, Surgical 1.6%, Medical 12.2%, A&E 6.5%, General practice 59.4% (59.2% when computed from Table 7-9).

## Definitions and footnotes printed in the report
- 7-1: "# The Methodology has been changed from 2020" (applies to Total OPD Visits, Surgical Services, Dental Services). "* The Methodology of Radiology number has been changed from 2020". "*From 2020 This indicator was changed to (Surgical procedures done in Operation Theater)".
- 7-3 / 7-6: "Workdays are: Sunday to Thursday, without official government holidays."
- 7-4 / 7-7: "Official holidays are Friday and Saturday of each week in addition to other official holidays."
- 7-10 (and by extension 7-11, 7-12): primary health care level "Includes Outpatient in Health Centers, Local Hospitals & Extended Health Centers except Ar Rahmah Hosp., Bawshar EHC & Wattya EHC & As Seeb EHC".
- 7-13..7-15: secondary and tertiary level "Includes Outpatient in Governorate Hospitals & Wilayat Hospitals and Ar Rahmah Hosp., Bawshar EHC & Wattya EHC & As Seeb EHC".
- 7-16: "Initial Opening Hay AL Salaam Complex was in October 2024".
- 7-8, 7-9: Muscat is marked "*" but no footnote is printed.
- 7-20: a QR code links to per-health-centre visit counts; those are not in the PDF.
- Institution types used by the report: Health Centres, Extended Health Centres (polyclinics / "health complexes"), Local Hospitals, Wilayat Hospitals, Governorate Hospitals. Table 7-17 "Governorate Hospitals" includes the national referral hospitals in Muscat (Royal, Khowlah, An Nahdah, Al Masarra, Muscat Taafi) and "As Sultan Qaboos H" (Dhofar: 7-13 Dhofar 601,060 = As Sultan Qaboos H 499,463 + Al Mazyunah wilayat hospital 101,597).
- Hospital tables (7-16, 7-17, 7-18) merge general practice with accident & emergency in one row ("GP / A & E"). Only Table 7-9 separates "Accident & Emergency Clinics" (1,046,577) from "General Practice Clinics" (9,544,389), and only by governorate, not by facility level.
- No table in this section splits visits into new vs repeat, and none gives referral counts. Omani / non-Omani is available by institution type, governorate, wilayat (PHC) - not by specialty.

## Label / numbering problems in the report
- PDF 244: English caption reads "Table 7 - 19 ... in MOH Health Centers"; Arabic caption is 20-7. Recorded as Table 7-20.
- PDF 245: English caption "Table 7-20: Renal Dialysis" is really Table 7-21 (Arabic 21-7, continuation pages say 7-21); outside this section.
- PDF 238: continuation of 7-16 is captioned "Count: Table 7 - 16".
- 7-10 prints "Snaw", 7-12 "Sinaw"; recorded as Sinaw.
- 7-15 title says "Expatriates" and "Secondary" only; same layout and footnote as 7-13/7-14.

## Values recorded as printed that look wrong (not corrected)
- 7-1: "At Health Centres/Extended HC" 2021 printed "8,583568"; total discharges 2020 "256612"; surgical procedures 2025 "101682". The text layer has a hidden second value "400,668" above dialysis sessions 2025; the rendered page shows 401,560 (recorded).
- 7-1 vs chapter text (PDF 208): text says 313,798 discharges, 3,056 inpatients/day, occupancy 59.8%; table says 312,555 and 60.5% (the Arabic text agrees with the table).
- 7-10 Ad Dakhliyah: Bid Bid daily averages printed 1633 / 4701 next to governorate Total 1647 / 4663 (7-11 gives Bid Bid 97 / 324). Al-Jabal Al-Akhder 99 / 332 in 7-10 vs 70 / 117 in 7-11.
- 7-10 vs 7-11 Ash Sharqiyah North: daily averages for Sinaw (215/410 vs 4/128) and Dima Wa At Taiyyin (4/128 vs 212/403) appear swapped between the two tables. Total visits are consistent.
- 7-11 Muscat governorate Total weekdays printed 13,304 (wilayat values sum to about 6,356). 7-11 Al Batinah North weekday averages are roughly half of those in 7-10 for the same visit totals.
- 7-12: Ash Sharqiyah North Total avg visit/person 0.9 (wilayats 0.01-0.5); Ash Sharqiyah South Total weekdays 46; Al Batinah South wilayat rows (Al Awabi 8/24 with 923 visits, Barka 1/3 with 15,014 visits) are misaligned between daily averages and totals.
- 7-16 Al Musanaah: weekdays 167, official holidays 333, average daily 563.
- 7-18: As Suwaiq wilayat hospital has 935 visits in total and no GP/A&E figure. Jaalan Bani Bu Ali gynaecology and ante/post-natal both 3097.
- 7-19 and 7-20: the "Birth Spacing" column (local hospitals 162,290; health centres 266,985) is far larger than "Natal Care & Gynaecology" / "Ante- & Post-Natal" (10,782; 60,569). Against Table 7-9 (national birth spacing 105,067; ante & post-natal 636,359) the two column headings look swapped in both tables. INFERRED, not corrected: residual after removing 7-16/7-17/7-18 is birth spacing 74,831 and ante/post-natal 335,656 (+ gynaecology 83,472), versus 71,351 and 429,275 under the swapped reading - closer, but not exact.
- 7-19 Qurayyat Hospital: "Natal Care & Gynaecology" cell is empty (other empty cells in that table print "-").

## Reconciliation
193 checks passed, 20 failed. Checks: row and column sums against every printed total; cross-table equalities.

### Failed
- 7-9 national dental 544787 vs 7-1 dental visits 2025 544788
- 7-10 PHC total 12452959 + 7-13 secondary/tertiary total 3685285 = 16138244 vs 7-2 grand total 16,123,944 (diff 14300)
- 7-16 Ophthalmology Clinics: sum of 19 EHCs 194411 vs printed Total Visits 192399 (diff 2012)
- 7-16 Gynaecology: sum of 19 EHCs 88950 vs printed Total Visits 86669 (diff 2281)
- 7-16 Ante- & Post-Natal Care Clinics: sum of 19 EHCs 139388 vs printed Total Visits 137589 (diff 1799)
- 7-16 Birth Spacing Clinics: sum of 19 EHCs 27120 vs printed Total Visits 26731 (diff 389)
- 7-16 Child Health, Immunization & Paediatric Clinics: sum of 19 EHCs 387764 vs printed Total Visits 386956 (diff 808)
- 7-16 Nephrology: sum of 19 EHCs 10052 vs printed Total Visits 9805 (diff 247)
- 7-16 Al Musanaah: sum of specialties 247341 vs printed Total 205639 (diff 41702)
- 7-16: sum of the 16 printed specialty row totals 4066231 vs printed grand total 4032065 (diff 34166)
- 7-16: sum of all specialty x EHC cells 4073767 vs printed grand total 4032065 (diff 41702)
- 7-16 EHC printed totals grouped by governorate (my grouping: Al Buraymi = Buraymi) 238711 vs 7-8 EHC 232711 (diff 6000)
- 7-16 EHC printed totals grouped by governorate (my grouping: Al Batinah North = Sohar+Saham+Khaburah+Shinas+As Suwayq) 1535097 vs 7-8 EHC 1510097 (diff 25000)
- 7-16 EHC printed totals grouped by governorate (my grouping: Al Batinah South = Ar Rustaq+Al Musanaah+Barka) 700298 vs 7-8 EHC 731298 (diff -31000)
- 7-17 grand total 2686507 vs 7-2 Governorate Hospitals 2686510 (diff -3)
- 7-19 column Official Holidays: sum of 32 hospitals 2976 vs printed Total 2977 (diff -1)
- 7-20 vs 7-8 Health Centres, Muscat: 1687895 vs 1688895
- 7-20 vs 7-8 Health Centres, Dhofar: 908335 vs 906331
- 7-20 vs 7-8 Health Centres, Al Batinah North: 1306302 vs 1307302
- 7-20 vs 7-8 Health Centres, Al Wusta: 183839 vs 183843

Reading of the failures:
- 7-16: every cell agrees with the page image. Six specialty row totals omit the Murtfaat Al Amirat column (differences equal that column's cells exactly). The Al Musanaah column total 205,639 is 41,702 below the sum of its cells; the printed grand total 4,032,065 equals the sum of printed column totals. Grouped by governorate, the printed EHC totals differ from Table 7-8 for Al Buraymi (+6,000), Al Batinah North (+25,000) and Al Batinah South (-31,000); the governorate grouping of EHCs is mine, not the report's.
- 7-17: grand total 2,686,507 vs 2,686,510 in Tables 7-2 / 7-1 (3 visits).
- 7-20 vs 7-8: health-centre totals differ for Muscat (-1,000), Dhofar (+2,004), Al Batinah North (-1,000), Al Wusta (-4); both tables are internally consistent and both sum to 7,000,220.
- 7-9 dental 544,787 vs 7-1 544,788.
- 7-10 PHC total 12,452,959 + 7-13 secondary/tertiary total 3,685,285 = 16,138,244, 14,300 more than the 16,123,944 grand total. Neither figure can be rebuilt exactly from Tables 7-16..7-20 using the footnoted definitions (Wattya EHC does not appear in Table 7-16).
- 7-19 official-holiday average: 2,976 vs 2,977 (rounding).

### Passed
- 7-1 2025: hospitals 5091659 + HC/EHC 11032285 = 16123944 vs printed total 16123944
- 7-1 2024: hospitals 4923605 + HC/EHC 10722585 = 15646190 vs printed total 15646190
- 7-1 2023: hospitals 4665614 + HC/EHC 10667863 = 15333477 vs printed total 15333477
- 7-1 2022: hospitals 4593721 + HC/EHC 10305569 = 14899290 vs printed total 14899290
- 7-1 2021: hospitals 3942551 + HC/EHC 8583568 = 12526119 vs printed total 12526119
- 7-1 2020: hospitals 3266424 + HC/EHC 7250551 = 10516975 vs printed total 10516975
- 7-1 2015: hospitals 4125366 + HC/EHC 11251137 = 15376503 vs printed total 15376503
- 7-1 2010: hospitals 3425773 + HC/EHC 8967519 = 12393292 vs printed total 12393292
- 7-1 2005: hospitals 4348261 + HC/EHC 6268649 = 10616910 vs printed total 10616910
- 7-1 2000: hospitals 5267649 + HC/EHC 4638551 = 9906200 vs printed total 9906200
- 7-2..7-4 internal sums (institution types, ages, sexes, nationalities): 297 checks, 0 failures
- 7-3 workdays + 7-4 holidays = 7-2 all days, Health Centres: 6065623+934597=7000220 vs 7000220
- 7-3 workdays + 7-4 holidays = 7-2 all days, Extended Health Centres: 3457878+574187=4032065 vs 4032065
- 7-3 workdays + 7-4 holidays = 7-2 all days, Local Hospitals: 1370125+351313=1721438 vs 1721438
- 7-3 workdays + 7-4 holidays = 7-2 all days, Wilayat Hospitals: 561359+122352=683711 vs 683711
- 7-3 workdays + 7-4 holidays = 7-2 all days, Governorate Hospitals: 2423719+262791=2686510 vs 2686510
- 7-3 workdays + 7-4 holidays = 7-2 all days, All institutions: 13878704+2245240=16123944 vs 16123944
- 7-5..7-7 internal sums: 315 checks, 0 failures (failures listed above)
- 7-5 grand total equals 7-2 grand total 16,123,944
- 7-5 Total column equals 7-2 Total column for every nationality/sex/age cell (0 mismatches)
- 7-8 column All institutions: sum of governorates 16123944 vs printed National Total 16123944 (diff 0)
- 7-8 column Health Centres: sum of governorates 7000220 vs printed National Total 7000220 (diff 0)
- 7-8 column Extended Health Centres: sum of governorates 4032065 vs printed National Total 4032065 (diff 0)
- 7-8 column Hospitals: sum of governorates 5091659 vs printed National Total 5091659 (diff 0)
- 7-8 governorate totals equal 7-5 governorate totals (mismatches: [])
- 7-8 national HC / EHC / Hospitals equal 7-2 (Hospitals = local+wilayat+governorate = 5,091,659)
- 7-9 column Total: sum of governorates 16123944 vs printed National Total 16123944 (diff 0)
- 7-9 column Dental Clinics: sum of governorates 544787 vs printed National Total 544787 (diff 0)
- 7-9 column Child Health, Immunization and Paediatric Clinics: sum of governorates 1717352 vs printed National Total 1717352 (diff 0)
- 7-9 column Birth Spacing Clinics: sum of governorates 105067 vs printed National Total 105067 (diff 0)
- 7-9 column Ante & Post-Natal Clinics: sum of governorates 636359 vs printed National Total 636359 (diff 0)
- 7-9 column Gynaecology Clinics: sum of governorates 314784 vs printed National Total 314784 (diff 0)
- 7-9 column Surgical Clinics: sum of governorates 254545 vs printed National Total 254545 (diff 0)
- 7-9 column Medical Clinics: sum of governorates 1960084 vs printed National Total 1960084 (diff 0)
- 7-9 column Accident & Emergency Clinics: sum of governorates 1046577 vs printed National Total 1046577 (diff 0)
- 7-9 column General Practice Clinics: sum of governorates 9544389 vs printed National Total 9544389 (diff 0)
- 7-10 Ad Dakhliyah: sum of wilayats = governorate Total 1353847
- 7-10 Adh Dhahirah: sum of wilayats = governorate Total 714173
- 7-10 Al Batinah North: sum of wilayats = governorate Total 2859289
- 7-10 Al Batinah South: sum of wilayats = governorate Total 1591520
- 7-10 Al Buraymi: sum of wilayats = governorate Total 293231
- 7-10 Al Wusta: sum of wilayats = governorate Total 266804
- 7-10 Ash Sharqiyah North: sum of wilayats = governorate Total 745417
- 7-10 Ash Sharqiyah South: sum of wilayats = governorate Total 1379524
- 7-10 Dhofar: sum of wilayats = governorate Total 1281871
- 7-10 Musandam: sum of wilayats = governorate Total 109131
- 7-10 Muscat: sum of wilayats = governorate Total 1858152
- 7-10: sum of governorate totals 12452959 vs printed overall Total 12452959 (diff 0)
- 7-11 Ad Dakhliyah: sum of wilayats = governorate Total 1320538
- 7-11 Adh Dhahirah: sum of wilayats = governorate Total 699405
- 7-11 Al Batinah North: sum of wilayats = governorate Total 2802898
- 7-11 Al Batinah South: sum of wilayats = governorate Total 1558279
- 7-11 Al Buraymi: sum of wilayats = governorate Total 274874
- 7-11 Al Wusta: sum of wilayats = governorate Total 252789
- 7-11 Ash Sharqiyah North: sum of wilayats = governorate Total 731676
- 7-11 Ash Sharqiyah South: sum of wilayats = governorate Total 1351748
- 7-11 Dhofar: sum of wilayats = governorate Total 1165927
- 7-11 Musandam: sum of wilayats = governorate Total 91030
- 7-11 Muscat: sum of wilayats = governorate Total 1738876
- 7-11: sum of governorate totals 11988040 vs printed overall Total 11988040 (diff 0)
- 7-12 Ad Dakhliyah: sum of wilayats = governorate Total 33309
- 7-12 Adh Dhahirah: sum of wilayats = governorate Total 14768
- 7-12 Al Batinah North: sum of wilayats = governorate Total 56391
- 7-12 Al Batinah South: sum of wilayats = governorate Total 33241
- 7-12 Al Buraymi: sum of wilayats = governorate Total 18357
- 7-12 Al Wusta: sum of wilayats = governorate Total 14015
- 7-12 Ash Sharqiyah North: sum of wilayats = governorate Total 13741
- 7-12 Ash Sharqiyah South: sum of wilayats = governorate Total 27776
- 7-12 Dhofar: sum of wilayats = governorate Total 115944
- 7-12 Musandam: sum of wilayats = governorate Total 18101
- 7-12 Muscat: sum of wilayats = governorate Total 119276
- 7-12: sum of governorate totals 464919 vs printed overall Total 464919 (diff 0)
- 7-10 = 7-11 + 7-12 on total visits per row (0 mismatches, listed above)
- 7-13: sum of governorates 3685285 vs printed National Total 3685285 (diff 0)
- 7-14: sum of governorates 3456243 vs printed National Total 3456243 (diff 0)
- 7-15: sum of governorates 229042 vs printed National Total 229042 (diff 0)
- 7-16 GP / A & E: sum of 19 EHCs 2158628 vs printed Total Visits 2158628 (diff 0)
- 7-16 General Medicine Clinics: sum of 19 EHCs 293099 vs printed Total Visits 293099 (diff 0)
- 7-16 Diabetology Clinics: sum of 19 EHCs 102517 vs printed Total Visits 102517 (diff 0)
- 7-16 Dermatology Clinics: sum of 19 EHCs 156009 vs printed Total Visits 156009 (diff 0)
- 7-16 Psychiatric Clinic: sum of 19 EHCs 69240 vs printed Total Visits 69240 (diff 0)
- 7-16 General Surgery Clinics: sum of 19 EHCs 52010 vs printed Total Visits 52010 (diff 0)
- 7-16 Orthopedic Clinics: sum of 19 EHCs 131117 vs printed Total Visits 131117 (diff 0)
- 7-16 Ear, Nose and Throat Clinics: sum of 19 EHCs 129027 vs printed Total Visits 129027 (diff 0)
- 7-16 Plastic Surgery: sum of 19 EHCs 1335 vs printed Total Visits 1335 (diff 0)
- 7-16 Dental Clinics: sum of 19 EHCs 133100 vs printed Total Visits 133100 (diff 0)
- 7-16 Total: sum of 19 EHCs 4032065 vs printed Total Visits 4032065 (diff 0)
- 7-16 Sohar: sum of specialties 353903 vs printed Total 353903 (diff 0)
- 7-16 Saham: sum of specialties 332612 vs printed Total 332612 (diff 0)
- 7-16 Jaalan Bani Bu Ali: sum of specialties 353033 vs printed Total 353033 (diff 0)
- 7-16 Sur: sum of specialties 298991 vs printed Total 298991 (diff 0)
- 7-16 Nizwa: sum of specialties 192667 vs printed Total 192667 (diff 0)
- 7-16 Bahla: sum of specialties 150707 vs printed Total 150707 (diff 0)
- 7-16 Seeb: sum of specialties 127143 vs printed Total 127143 (diff 0)
- 7-16 Hay As Salam: sum of specialties 23331 vs printed Total 23331 (diff 0)
- 7-16 Bawshar: sum of specialties 125102 vs printed Total 125102 (diff 0)
- 7-16 Quriyat: sum of specialties 78690 vs printed Total 78690 (diff 0)
- 7-16 Buraymi: sum of specialties 238711 vs printed Total 238711 (diff 0)
- 7-16 Ibri: sum of specialties 168804 vs printed Total 168804 (diff 0)
- 7-16 Ar Rustaq: sum of specialties 227835 vs printed Total 227835 (diff 0)
- 7-16 Barka: sum of specialties 266824 vs printed Total 266824 (diff 0)
- 7-16 Khaburah: sum of specialties 293210 vs printed Total 293210 (diff 0)
- 7-16 Shinas: sum of specialties 290132 vs printed Total 290132 (diff 0)
- 7-16 Murtfaat Al Amirat: sum of specialties 39491 vs printed Total 39491 (diff 0)
- 7-16 As Suwayq: sum of specialties 265240 vs printed Total 265240 (diff 0)
- 7-16: sum of the 19 printed EHC column totals 4032065 vs printed grand total 4032065 (diff 0)
- 7-16 EHC printed totals grouped by governorate (my grouping: Muscat = Seeb+Hay As Salam+Bawshar+Quriyat+Murtfaat Al Amirat) 393757 vs 7-8 EHC 393757 (diff 0)
- 7-16 EHC printed totals grouped by governorate (my grouping: Ad Dakhliyah = Nizwa+Bahla) 343374 vs 7-8 EHC 343374 (diff 0)
- 7-16 EHC printed totals grouped by governorate (my grouping: Ash Sharqiyah South = Jaalan Bani Bu Ali+Sur) 652024 vs 7-8 EHC 652024 (diff 0)
- 7-16 EHC printed totals grouped by governorate (my grouping: Adh Dhahirah = Ibri) 168804 vs 7-8 EHC 168804 (diff 0)
- 7-16 grand total equals 7-2 Extended Health Centres 4,032,065
- 7-17 GP / A & E: sum of 15 hospitals 813119 vs printed Total 813119 (diff 0)
- 7-17 General Medicine Clinics: sum of 15 hospitals 260913 vs printed Total 260913 (diff 0)
- 7-17 Cardiology Clinics: sum of 15 hospitals 74100 vs printed Total 74100 (diff 0)
- 7-17 Gastro-enterology Clinics: sum of 15 hospitals 9713 vs printed Total 9713 (diff 0)
- 7-17 Nephrology Clinics: sum of 15 hospitals 34373 vs printed Total 34373 (diff 0)
- 7-17 Dermatology Clinics: sum of 15 hospitals 49381 vs printed Total 49381 (diff 0)
- 7-17 Neurology Clinics: sum of 15 hospitals 44830 vs printed Total 44830 (diff 0)
- 7-17 Psychiatric Clinics: sum of 15 hospitals 50404 vs printed Total 50404 (diff 0)
- 7-17 Oncology Clinics: sum of 15 hospitals 17845 vs printed Total 17845 (diff 0)
- 7-17 General Surgery Clinics: sum of 15 hospitals 158832 vs printed Total 158832 (diff 0)
- 7-17 Urology Clinics: sum of 15 hospitals 35049 vs printed Total 35049 (diff 0)
- 7-17 Orthopaedic Clinics: sum of 15 hospitals 216616 vs printed Total 216616 (diff 0)
- 7-17 Plastic Surgery Clinics: sum of 15 hospitals 24969 vs printed Total 24969 (diff 0)
- 7-17 Hand Surgery Clinics: sum of 15 hospitals 16704 vs printed Total 16704 (diff 0)
- 7-17 Ophthalmology Clinics: sum of 15 hospitals 195215 vs printed Total 195215 (diff 0)
- 7-17 Ear, Nose and Throat Clinics: sum of 15 hospitals 138696 vs printed Total 138696 (diff 0)
- 7-17 Gynae. & Obstetric Clinics: sum of 15 hospitals 129011 vs printed Total 129011 (diff 0)
- 7-17 Antenatal & Postnatal: sum of 15 hospitals 147114 vs printed Total 147114 (diff 0)
- 7-17 Neonatal: sum of 15 hospitals 1401 vs printed Total 1401 (diff 0)
- 7-17 Child Health, Immunization & Paediatrics Clinic: sum of 15 hospitals 189325 vs printed Total 189325 (diff 0)
- 7-17 Dental Clinics: sum of 15 hospitals 65429 vs printed Total 65429 (diff 0)
- 7-17 Birth Spacing: sum of 15 hospitals 1782 vs printed Total 1782 (diff 0)
- 7-17 Fertility: sum of 15 hospitals 11686 vs printed Total 11686 (diff 0)
- 7-17 Total Visits: sum of 15 hospitals 2686507 vs printed Total 2686507 (diff 0)
- 7-17 Al Buraymi: sum of specialties 131655 vs printed Total Visits 131655 (diff 0)
- 7-17 Khasab: sum of specialties 140612 vs printed Total Visits 140612 (diff 0)
- 7-17 As Sultan Qaboos H: sum of specialties 499463 vs printed Total Visits 499463 (diff 0)
- 7-17 Muscat Taafi: sum of specialties 1974 vs printed Total Visits 1974 (diff 0)
- 7-17 Al Masarra: sum of specialties 21385 vs printed Total Visits 21385 (diff 0)
- 7-17 An Nahdah: sum of specialties 153094 vs printed Total Visits 153094 (diff 0)
- 7-17 Khowlah: sum of specialties 231036 vs printed Total Visits 231036 (diff 0)
- 7-17 Royal: sum of specialties 287605 vs printed Total Visits 287605 (diff 0)
- 7-17 Hayma: sum of specialties 50743 vs printed Total Visits 50743 (diff 0)
- 7-17 Ibri: sum of specialties 172545 vs printed Total Visits 172545 (diff 0)
- 7-17 Ibra: sum of specialties 199240 vs printed Total Visits 199240 (diff 0)
- 7-17 Sur: sum of specialties 101109 vs printed Total Visits 101109 (diff 0)
- 7-17 Ar Rustaq: sum of specialties 180911 vs printed Total Visits 180911 (diff 0)
- 7-17 Sohar: sum of specialties 268528 vs printed Total Visits 268528 (diff 0)
- 7-17 Nizwa: sum of specialties 246607 vs printed Total Visits 246607 (diff 0)
- 7-17 Total: sum of specialties 2686507 vs printed Total Visits 2686507 (diff 0)
- 7-18 GP / A & E / Casualty: sum of 6 hospitals 431286 vs printed Total 431286 (diff 0)
- 7-18 General Medicine Clinics: sum of 6 hospitals 45923 vs printed Total 45923 (diff 0)
- 7-18 Dermatology Clinics: sum of 6 hospitals 22956 vs printed Total 22956 (diff 0)
- 7-18 Psychiatric Clinics: sum of 6 hospitals 4284 vs printed Total 4284 (diff 0)
- 7-18 General Surgery Clinics: sum of 6 hospitals 32669 vs printed Total 32669 (diff 0)
- 7-18 Orthopaedic Clinics: sum of 6 hospitals 27089 vs printed Total 27089 (diff 0)
- 7-18 Ophthalmology Clinics: sum of 6 hospitals 18813 vs printed Total 18813 (diff 0)
- 7-18 ENT Clinics: sum of 6 hospitals 16266 vs printed Total 16266 (diff 0)
- 7-18 Gynaecology: sum of 6 hospitals 15632 vs printed Total 15632 (diff 0)
- 7-18 Ante- & Post-Natal Care C.: sum of 6 hospitals 16000 vs printed Total 16000 (diff 0)
- 7-18 Birth Spacing Clinics: sum of 6 hospitals 1723 vs printed Total 1723 (diff 0)
- 7-18 Child Health, Immunization & Paediatric Clinics: sum of 6 hospitals 31391 vs printed Total 31391 (diff 0)
- 7-18 Nephrology: sum of 6 hospitals 2652 vs printed Total 2652 (diff 0)
- 7-18 Dental Clinics: sum of 6 hospitals 17027 vs printed Total 17027 (diff 0)
- 7-18 Total Visits: sum of 6 hospitals 683711 vs printed Total 683711 (diff 0)
- 7-18 Total: sum of specialties 683711 vs printed Total Visits 683711 (diff 0)
- 7-18 As Suwaiq: sum of specialties 935 vs printed Total Visits 935 (diff 0)
- 7-18 Al Mazyunah: sum of specialties 101597 vs printed Total Visits 101597 (diff 0)
- 7-18 Samail: sum of specialties 219145 vs printed Total Visits 219145 (diff 0)
- 7-18 Jaalan Bani Bu Ali: sum of specialties 85169 vs printed Total Visits 85169 (diff 0)
- 7-18 Sinaw: sum of specialties 226634 vs printed Total Visits 226634 (diff 0)
- 7-18 Bahla: sum of specialties 50231 vs printed Total Visits 50231 (diff 0)
- 7-18 grand total equals 7-2 Wilayat Hospitals 683,711
- 7-19 column Weekdays: sum of 32 hospitals 5547 vs printed Total 5547 (diff 0)
- 7-19 column Total Visits: sum of 32 hospitals 1721438 vs printed Total 1721438 (diff 0)
- 7-19 column Dental Clinics: sum of 32 hospitals 65193 vs printed Total 65193 (diff 0)
- 7-19 column Birth Spacing Clinic: sum of 32 hospitals 162290 vs printed Total 162290 (diff 0)
- 7-19 column Natal Care & Gynaecology Clinics: sum of 32 hospitals 10782 vs printed Total 10782 (diff 0)
- 7-19 column Child Health & Immunization: sum of 32 hospitals 82246 vs printed Total 82246 (diff 0)
- 7-19 column Surgery Clinics: sum of 32 hospitals 11048 vs printed Total 11048 (diff 0)
- 7-19 column Internal Medicine Clinics: sum of 32 hospitals 298039 vs printed Total 298039 (diff 0)
- 7-19 column General Practice Clinics: sum of 32 hospitals 1091840 vs printed Total 1091840 (diff 0)
- 7-19 grand total equals 7-2 Local Hospitals 1,721,438
- 7-20 column Official Holidays: sum of governorates 7574 vs printed National Total 7574 (diff 0)
- 7-20 column Weekdays: sum of governorates 23391 vs printed National Total 23391 (diff 0)
- 7-20 column Total Visits: sum of governorates 7000220 vs printed National Total 7000220 (diff 0)
- 7-20 column Dental Clinic: sum of governorates 264040 vs printed National Total 264040 (diff 0)
- 7-20 column Birth Spacing: sum of governorates 266985 vs printed National Total 266985 (diff 0)
- 7-20 column Ante- & Post-Natal Care Clinics: sum of governorates 60569 vs printed National Total 60569 (diff 0)
- 7-20 column Child Health & Immunization Clinics: sum of governorates 755931 vs printed National Total 755931 (diff 0)
- 7-20 column General Practice Clinics: sum of governorates 5652695 vs printed National Total 5652695 (diff 0)
- 7-20 national total equals 7-2 Health Centres 7,000,220

## Checker corrections
Independent check against the page images (PDF pages 210-224, 226, 228-241, 243, 244 rendered with the Read tool), not only the text layer.

Coverage:
- 7-1: all 290 cells compared with the image (PDF 210-211). 0 errors. Dialysis sessions 2025 = 401,560 on the rendered page (hidden text-layer value 400,668 correctly ignored).
- 7-2..7-4: 312 cells asserted from the images (28 nationality/sex/age rows x 6 institution columns + avg/day + visits/person, plus all percentage and average-per-day footer rows). 0 errors. Omani/non-Omani and male/female blocks are in the correct order.
- 7-5..7-7: 300 visit cells (25 full rows x 12 columns) plus all 72 percentage cells asserted from the images. 0 errors. Column order (Al Wusta ... Muscat, Total) is assigned correctly.
- 7-8 (84 cells), 7-9 (120), 7-13..7-15 (144), 7-18 (126), 7-20 (96): every cell compared with the image. 0 errors.
- 7-10..7-12 (900 cells): every row compared with the images of PDF 228-233, including the two-panel layout. 0 errors; the odd daily-average cells listed above are printed that way.
- 7-16 (417), 7-17 (432), 7-19 (330): every row compared with the images. 0 errors. 7-16 "Average daily visits" for all EHCs is printed 11,017 in the footer row and 11,047 in the Total row; both recorded as printed.
- Row and column sums recomputed for 7-9, 7-16, 7-17, 7-18, 7-19, 7-20: same results as the extractor's log (only the already-listed 7-16 and 7-19 holiday-average discrepancies).

Changes made to the CSV files:
- t7-05_07_opd_visits_by_governorate_nationality_sex_age.csv: governorate label "Al Buraimi" (75 rows; the spelling printed in Tables 7-5..7-7) renamed to "Al Buraymi" so it joins with the other files. No numeric value changed in any file.
- Not changed, but note for joins: this file uses "Total" for the all-governorate column where 7-8, 7-9, 7-13..7-15 and 7-20 use "National Total".

Corrections to derived statements in the extractor's report (the CSV data are right; the counts derived from them were not):
- 7-17 nephrology clinics have visits at 11 of the 15 governorate hospitals, not 10 (Al Buraymi, Khasab, As Sultan Qaboos, Royal, Hayma, Ibri, Ibra, Sur, Ar Rustaq, Sohar, Nizwa).
- 7-16 number of EHCs with visits > 0: ENT 14 (not 13), Birth spacing 16 (not 15), Nephrology 8 (not 7; includes Saham 7 and Bahla 12 visits). Other counts confirmed.
- 7-17 An Nahdah is not only ophthalmology / ENT / dental: it also reports GP/A&E 30,385, general medicine 11,322, fertility 6,189 and child health 931.
- 7-19 / 7-20 heading swap: the Arabic headings are in the same (mirrored) order as the English ones, so the page gives no evidence of a swap; it remains an inference from magnitudes only.
