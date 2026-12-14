# Oman care calibration

> **Superseded for staffing and visit volumes (care network, Annual Health Report 2025).**
> The two roster rows below and the 2024 workforce ratios described under the sources no
> longer drive the simulation. Institutions, clinics and clinician posts now come from the
> 2025 report and are placed per clinic; see [the care network](CARE_NETWORK.md). Because
> every encounter is now attributed to a different institution and clinician, the visit
> rates in this document were measured on the previous network and have not been re-run.
> Attendance settings are unchanged.


This historical experiment used nine pathways. See [the current 40-pathway evaluation](OMAN_LOCALIZATION.md) for the expanded generator.

## Results

Two independent confirmation seeds generated 2,000 living Omani patients at 31 December 2024. The validation population differs from the smaller dashboard example. These estimates apply to the tested engine build and Oman overlay.

| Measure | Simulation | External comparison | Interpretation |
| --- | ---: | ---: | --- |
| Outpatient visits per person during 2024 | 4.977 | 5.0 | Annual volume proxy |
| Attendance over exported histories | 76.59% | 77.7% | Hospital study used as a proxy outside its sample |
| Nurses per physician | 2.330 | 2.330 | Roster target, rounded to whole people |
| General practitioners per specialist including consultants | 1.356 | 1.355 | Roster target, rounded to whole people |

| Seed | Patients | 2024 outpatient visits | Completed pathway visits, lifetime | Missed attempts, lifetime | Type 2 diagnoses | Saw dietitian | Pending dietitian referral |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 91 | 1,000 | 4,887 | 8,997 | 2,776 | 66 | 65 | 1 |
| 92 | 1,000 | 5,067 | 8,521 | 2,577 | 68 | 67 | 1 |

The simulation recorded 34 further undiagnosed type 2 cases. The high dietitian reach among diagnosed cases follows the decision to refer every recorded diabetes episode and retry missed visits. It is a scenario outcome. A [Muscat primary care study](https://pmc.ncbi.nlm.nih.gov/articles/PMC7672526/) describes diabetes teams with dietitians and need-based referral. It does not establish a national dietitian referral rate.

## Sources and parameter mapping

* [Ministry of Health, Annual Health Report 2024](https://www.moh.gov.om/media/m00nvdlk/annual-health-report-2024.pdf), table 4-6. The ministry reported 4,157 GPs, 2,364 specialists, 704 consultants and 16,837 nurses. Starting with one clinician per configured specialty, the extension scales general practice to the specialist count and nursing to the resulting physician count. It adds GPs at primary sites and allocates nursing positions in proportion to doctors at each site. The 120 participating facilities have 358 GPs, 264 specialists, 1,449 nursing slots and 76 dietitians. Synthea's clinical nurse specialist category represents the nursing pool. The mix describes a shared network, including unused staff. It does not estimate staff density, credentials, service capacity or real facility rosters. One dietitian per participating primary site is an assumption.
* The same report, table 7-8, reports 5.0 annual Ministry outpatient visits per Omani national. We use ambulatory, outpatient and wellness encounters during the calendar year divided by living Omani patients. Each encounter counts once, including any pathway visit. The simulated classes and survivor denominator only approximate the ministry definition. No national target is inferred for expatriates, individual diseases or dietitian visit counts.
* [Alawadhi et al., BMJ Open 2021, table 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC8375741/), 769,118 scheduled Royal Hospital appointments in 2014–18. The default hospital probabilities are the published attendance percentages by elapsed booking time. Oncology uses the reported 14.0% missed rate instead. The pooled 77.7% is a fallback for primary care. The appointment setting and case mix matter. An [extended health centre study](https://pmc.ncbi.nlm.nih.gov/articles/PMC10028408/) covers ophthalmology, ENT and dermatology, so its rates were not transferred to diabetes nursing and nutrition clinics.

| Days since booking | 0–30 | 31–60 | 61–90 | 91–120 | Over 120 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hospital attendance | 82.1% | 77.5% | 77.5% | 74.4% | 71.3% |

Each completed visit or missed attempt resets the booking clock. Initial bookings start at the referral. Retries default to 28 days. The engine tests one eligible appointment per simulation step. The attendance denominator is completed plus missed attempts. Unattempted referrals do not count as misses. The 17,518 completed and 5,353 missed attempts pool simulated lifetimes across both seeds. The difference from the study average reflects the simulated wait and specialty mix. These are comparisons to data used to choose the parameters. Independent seeds test simulation variability only.

## Follow-up frequency experiment

The experiment varied only the interval between completed visits by a common multiplier. Initial delays and one-time visits stayed fixed. The selection criterion was absolute deviation of pooled visits per person from 5.0. These were exploratory runs with 400 living patients per seed.

| Repeat interval multiplier | Seed 71 | Seed 72 | Pooled |
| --- | ---: | ---: | ---: |
| 0.80 | 4.7700 | 6.0675 | 5.41875 |
| 1.00 | 4.8050 | 5.8025 | 5.30375 |
| 1.25 | 4.2525 | 5.3675 | 4.81000 |

The best training candidate, 1.25, fell to 4.50125 on seeds 81 and 82. We rejected that adjustment and retained 1.00. The rerun script uses a 5% engineering tolerance to capture this decision. The tolerance was chosen during exploration. Seeds 91 and 92 were reserved for the final check. The original full-attendance and minimum-roster configuration averaged 5.18875 on seeds 71, 72, 81 and 82. The cohorts can change as the engine consumes random draws. These comparisons cannot isolate causal effects.

Individual visit delays and recurrence intervals, staff deployment by site, referral thresholds, attendance in primary care and clinical effects remain uncertain. No disease incidence factors were refitted. Model costs have no calibrated Omani currency interpretation.

## Reproduce

Run from the repository root with JDK 17+ and the Python dependencies. The experiment writes CSV outputs and a machine-readable report under `build/care_calibration`. It leaves the default configuration untouched.

```bash
bash java/build.sh
python -m omansynth.analysis.calibrate_care
python -m omansynth run -p 200 -s 42 --reference-date 20241231 --formats csv --output-dir output/care200
```

The exploration used the local engine SHA-256 `3ddc7251775c97d48d960dfccb0b5103468fe66403059ead3895f1f57b44f5d4`. The reference release SHA-256 is `1f3db1eba5fc4bb0808e1eab7a863801ddf77887ab71705f142ea9092390c15f`. It remains untested here. Set `SYNTHEA_JAR` to the desired local file and `SYNTHEA_STRICT_SHA256=1` to require the reference. Every new download must match the configured digest. Run metadata includes the actual hashes of both JARs.

The extension used for confirmation has SHA-256 `aedb95e73cc075105520ba053d8f6ede72fbbd790992bf2cba3ef8ce4f6d9418`. Initial confirmation runs exposed an upstream procedure and care plan key collision. The extension preserves the procedure on its encounter and claim and keeps the plan in the active index. Both seeds were rerun from scratch. The earlier interval grid used the extension before that fix.
