# Oman synthetic EHR pilot for Ministry review

**Decision.** Use this release for software integration, data-quality checks and controlled model stress tests. It provides a reproducible simulation of care for Omani nationals. It cannot establish clinical accuracy, fairness in Oman, national prevalence, specialist authorship of each event or household spending by disease. Expanding the cohort preserves systematic simulation errors.

**Version note.** These figures describe the original pilot with extension SHA-256 `6f243fe6fa1630b9267a812394d7a2afff2a99532406904e331712475b295db7`. An age audit later found adult developmental support visits assigned to paediatrics. The conference revision uses internal medicine from age 18, a scenario requiring clinical approval. It also handles empty clinical tables in small samples and adds visible laboratory and expense warnings. Use each new run's own manifest, validation and specialty report for current counts.

## What the 2025 Annual Health Report supports

The supplied Oman Ministry of Health Annual Health Report 2025 (`Annual_Report.pdf`, SHA-256 `8f9d7f91d79ff63c56f3cc08c8cbc5873a46e5f98a1abd3c1cd5c04e8094706e`) informs staffing ratios, hospital service availability and utilization comparisons. Page numbers below refer to the PDF.

| Evidence | How the generator uses it | Limitation |
|---|---|---|
| Table 4-6, p. 134. 4,643 GPs, 2,495 specialists, 772 consultants and 17,416 nurses | Scale the simulated workforce using 3,267 specialists including consultants and 7,910 doctors overall | No clinician-level caseloads, patient assignments or staff schedules |
| Tables 7-17 and 7-18, pp. 239–241. Outpatient activity by hospital and clinic | Positive activity at represented hospitals makes the site eligible. The 74,100 cardiology visits are distributed across five represented hospitals. Oncology activity includes 16,275 visits at Royal Hospital and 1,570 at Sultan Qaboos Hospital in Dhofar. | Activity counts cannot establish staffing or capacity. The closest eligible hospital and the specialty crosswalk are modeling choices. General medicine serves as a proxy for several specialties including endocrinology. |
| Tables 7-8 and 7-9, pp. 224 and 226 | Compare with 5.1 MOH outpatient visits per Omani national in 2025 | The all-nationality service mix uses a different population. The simulated annual proxy of 4.671 counts wellness, ambulatory and outpatient encounters among people alive at year-end. |
| Table 9-5, p. 437. Outpatient morbidity per 10,000 total population | Useful when defining comparable service-use measures | Repeat presentations and population scope preclude direct use as unique citizen disease prevalence. |
| Appendix, pp. 557–558. 2008 Oman World Health Survey indicators | Historical context for financial protection | Aggregate catastrophic and impoverishing expenditure indicators cannot determine current payments for an individual condition. |

The report contains aggregate statistics. Diagnosis-to-specialty rules, simulated appointments, attendance and referrals require clinical review. See [the care model](CARE_TEAMS.md) for role assignments, geographic assumptions and referral timing. The network is held fixed over simulated lifetimes.

## What the pilot generated

The two CSV partitions contain 1,000 distinct living Omani nationals on 31 December 2025, including 520 males and 480 females across all 11 governorates. Median age was 23. This cohort excludes expatriates. A whole-resident study needs a separate sampling frame and validation for both groups. Lifetime counts below include history before 2025.

* The cohort contains 106,730 encounters, 44,642 condition rows, 36,903 medications, 713,768 observations and 282,352 procedures. Some condition codes represent findings or administrative reminders.
* Of 237 distinct recorded codes, 67 appeared in the 40 referral pathways covering 95 configured codes, and 17 in the additional 19 dental and obstetric codes. The other 153 have no configured specialty lead. A primary care visit can be clinically appropriate for an unmapped condition.
* Of 28,037 episode teams, 1,092 had orders. The 1,679 orders included 636 same-clinician follow-ups and 1,043 transfers ordered to other clinicians. 517 people attended 7,946 scheduled visits, comprising 3,717 physician visits, 3,559 nursing visits and 670 dietitian visits. Orders can remain unfulfilled.
* The audit found no configured lead mismatch among 35,081 nonscheduled ambulatory, outpatient or virtual visits with a mapped primary reason. Scheduled encounters matched their configured roles and patient, provider and reason links. Hospital eligibility was checked against the configured clinic crosswalk. All 143,633 claim provider IDs agreed with the linked encounter. These checks establish internal consistency only.
* Across all settings, 7,582 of 12,694 condition rows with mapped codes and 6,117 of 20,779 medications with mapped indications were attached to the configured lead specialty. Other care includes GP, inpatient, emergency, preventive and multi-condition visits. A difference warrants review and does not prove inappropriate care.
* All 41 people with recorded type 2 diabetes attended at least one scheduled team visit. Only 4 of 41 diagnosis rows and 16 of 2,544 medications indicating type 2 diabetes were attached to an endocrinology encounter. Referral attendance cannot establish who authored an earlier record.

## How to inspect linked events

Use the root `specialty_coverage.csv` to inspect the whole cohort. Patient counts are distinct within a code. A person can appear under several codes. Visit event counts use the primary reason of mapped direct visits and scheduled visits of all roles. The last four columns evaluate each condition code and explicit medication indication across *all* settings. Unmapped rows have no lead to compare. Zeros in routing columns do not imply an absence of care.

The separate `specialist_events.csv` provides **111,940 events for review** across 23,386 encounters and 776 patients. It requires one linked team, a matching lead specialty, a compatible encounter reason and event timing within the visit (day precision for condition onset). It retains 2,351 matching diagnosis rows, 2,015 medications and 88,871 procedures with matching indications, and 18,703 observations linked by encounter only. It omits the visit-reason observation and HbA1c below 1%. The selected set heavily favors dental and obstetric care. It is unsuitable for estimating prevalence or treatment rates.

Use PARTITION, TABLE and DATA_ROW to look up the original CSV record, counting data records from 1 after the header. Join PATIENT and ENCOUNTER within a partition to encounters.PATIENT and encounters.Id. TEAM joins care_teams.Id and PROVIDER joins providers.Id. The provider is responsible for the visit. The source does not establish a separate prescriber, ordering clinician, laboratory performer or interpreting clinician. Observations labeled encounter_only have no verified condition indication.

For full histories, use each partition's care_team_encounters.csv. Its 63,642 links cover 56,596 distinct encounters, including 17,897 medication rows and 154,264 observations by encounter. Do not multiply event counts or costs when a visit belongs to multiple teams. Audit timing independently. In the raw data, 96 medication starts and 2,752 observation dates were later than the visit's calendar end date. Delayed results and erroneous links need separate review.

## Population and clinical quality

The pooled validation file compares 116 age and sex cells across 25 indicators with the repository's fitting targets. Weighted mean absolute error was **4.454 percentage points**. These overlapping targets are internal calibration checks. Independent data and larger samples are needed to assess generalization. Examples use the Omani STEPS 2025 targets for adults aged 18 and over.

| Indicator | Women simulated (n=275) | Women target | Men simulated (n=306) | Men target |
|---|---:|---:|---:|---:|
| Total diabetes, including undiagnosed | 8.73% | 15.4% | 10.13% | 12.3% |
| Diagnosed diabetes | 6.18% | 10.7% | 7.84% | 7.6% |
| Total hypertension | 24.36% | 27.4% | 27.78% | 32.9% |
| Obesity | 36.73% | 39.3% | 22.22% | 26.4% |

**Laboratory defect.** Of 3,641 HbA1c readings (LOINC 4548-4), 1,585 fell below 1%, concentrated in 8 of 79 people tested. The minimum was 0.6%. The [upstream HbA1c calculation](https://github.com/synthetichealth/synthea/blob/0857400eacbbecc5a67c7d05740efa227d22db39/src/main/java/org/mitre/synthea/modules/LifecycleModule.java#L800-L818) applies medication offsets to a modeled baseline. Review additive effects against local trajectories before evaluating glucose-control models. Raw readings remain intact. The dashboards flag and exclude seven affected latest adult results from HbA1c proportions. This screen does not establish the validity of the other values. Total diabetes prevalence uses the union of type 1 and type 2 simulation flags, counted once per person.

**Social determinants.** The generator combines national age and sex estimates with older geographic distributions. The 2023 MOH nutrition survey supplies education and household income bands for citizens aged 19–60. The pilot has 425 named income bands, 92 unknown responses and 483 blanks. Food insecurity, housing, transport and employment include scenario assumptions. The observed correlations among income, geography, disease and access need local validation. See [localization and source limitations](OMAN_LOCALIZATION.md).

**Disease burden and household costs.** All 26,465 patient expense rows had zero patient expenditure and zero insurance costs. Payer coverage equaled total claim cost for every encounter. Native amounts lack validated OMR prices. Zero here describes simulated coverage and says nothing about actual Omani households. Only 35 of 95 pathway codes directly matched the engine disability-weight table by code. A disability weight measures health loss and cannot substitute for financial cost.

Obtain current OMR tariffs, allowed amounts, drug and test prices, public and private benefit rules and representative payment distributions by condition, setting, payer and eligibility. Compute net out-of-pocket payments from patient-paid transactions after reimbursements, keeping premiums and indirect costs separate. Allocate each transaction once using an explicit indication or an agreed split, retaining an unallocated category. The pilot has 31,707 claims with a second diagnosis. Reconcile totals to patient-year payments before comparing spending distributions and catastrophic spending against household resources. Model disability, duration and premature mortality separately using appropriate local evidence and deceased cohorts.

## Reproduction and scale

Run from the repository root with the pinned engine and a new output directory. The pilot used population seeds 7311 and 7312 with clinician seed 7311. The manifest records both JAR checksums. The dashboards in this package each cover one 500-person partition. Use validation/validation_prevalence.csv at the root for pooled comparisons.

```bash
export SYNTHEA_JAR="$PWD/engine/synthea-with-dependencies.jar"
export SYNTHEA_STRICT_SHA256=1
python -m pytest -q
python -m omansynth run --population 1000 --batch-size 500 --seed 7311 --scope omani \
  --formats csv --no-dashboard --output-dir output/pilot
python scripts/specialty_coverage.py output/pilot --linked-events output/pilot/specialist_events.csv \
  > output/pilot/specialty_coverage.csv
python -m omansynth dashboard --csv output/pilot/part_00001/csv --reference-date 20251231 \
  --out output/pilot/part_00001/dashboard/epidemiology_dashboard.html
```

Generation took 148 seconds with concurrent tests and produced 775,139,337 bytes before dashboards and audit files. At this rate **one million living patients would take roughly 41 hours and 775 GB** for 2,000 sequential 500-person batches. This linear projection excludes extra exports, temporary space, backups and retries. It is untested at that size. The current workspace had about 55 GiB free.

Before scaling, benchmark 10,000 and then 100,000 on provisioned storage. Freeze settings and software, use non-overlapping seed ranges and verify record completeness and patient UUID uniqueness across every job. The runner checks UUIDs within a run and marks interrupted runs incomplete. It requires a fresh directory and has no automatic resume. Use independently restartable jobs and partition-scoped provider and facility joins. Avoid using civil numbers as unique keys.

## Conditions for a Ministry evaluation

1. Agree with MOH on the target population, care settings, time period, prediction task, acceptable error by subgroup and prohibited uses. Label every release synthetic.
2. Obtain local review of indication, specialty, referral, shared care, pediatric and emergency rules. Validate facility mix, actual ordering and performing roles, timing, lab trajectories, medication changes and outcomes against independent records or approved aggregates.
3. Refit on a development sample. Validate joint distributions, incidence, delays, missingness, multimorbidity, spending and service use by age, sex, nationality and governorate on held-out sites or years. Include uncertainty across seeds and check small subgroups.
4. Split by patient and prediction time. Exclude ground truth files, future events and end-of-run attributes from model inputs. Evaluate clinical discrimination, calibration, subgroup differences and safety on independently governed real Omani data before making deployment claims. Check identifiers, licensing and local FHIR profiles before exchanging files.
