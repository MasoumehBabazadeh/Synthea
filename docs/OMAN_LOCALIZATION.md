# Oman population and disease simulation

## Run

Follow the [installation instructions](../README.md#generate-a-small-cohort) first. These examples use the default reference date of 31 December 2025.

```bash
python -m omansynth run -p 500 -s 306 --module-source tietai --formats csv --output-dir output/alternate
python -m omansynth run -p 1000 -s 7311 --formats csv --batch-size 500 --no-dashboard --output-dir output/batch
```

The second command creates two partitions in a new directory. Batch generation requires full CSV tables. It holds the clinician seed constant, increments the population seed for each partition and checks for duplicate patient UUIDs within the run. Changing the partition size changes the sample.

* Check `batches.json` for a complete run and the requested living count. Interrupted batches cannot resume automatically.
* Keep facility, clinician and encounter joins within each partition. The root `validation/validation_prevalence.csv` pools each comparison by its eligible denominator. A partition dashboard covers only that partition.
* Measure storage and runtime on a small run with the intended formats before scaling. Use distinct seed ranges and verify UUID uniqueness across separate jobs.

## What the two profiles cover

The [Synthea revision](https://github.com/synthetichealth/synthea/tree/0857400eacbbecc5a67c7d05740efa227d22db39/src/main/resources/modules) has 242 JSON paths and the [TIET-AI revision](https://github.com/TIET-AI/tietai-synthea/tree/e0977c49e6c8d4063e501d49d5ef3dd81953f1ac/src/synthea/resources/modules) has 256. Their union contains 257 paths, including submodules. Of 241 shared paths, 170 files are identical and 71 differ. The source option selects one definition per shared path. Both profiles include all 15 TIET-AI additions and Synthea's additional scoliosis module. An upstream version difference may be superseded by a local override.

Both use Synthea's Java Generic Module Framework (GMF), clinical core and lifecycle. The TIET-AI option imports its JSON definitions. It does not run TIET-AI's Python engine, reproduce its core algorithms or include its separate plug-ins. Module availability does not guarantee execution of every state or clinical equivalence. The catalog inventories GMF definitions separately from Java core logic.

1. The resolver checks Git blob IDs against [catalog.json](../modules/vendor/gmf/catalog.json). Unmodified sources come from the engine, the 15 vendored JSON files and two ZIP archives of raw upstream variants. Archive entries are relative to the source directories linked above. To restore an entry, copy the original bytes at its pinned revision and path and run the source lock test. Unresolved differences fail the build.
2. Apply the existing exclusion, tuning, structural, onset and diagnosis rules. The tested build retained 197 upstream files, tuned 23, structurally changed 8, added 14 TIET-AI modules with local onset and one with original onset, and disabled 14 upstream definitions. It also generated 29 Oman modules. The extension adds one care module.
3. To add a new parameter, use [local_overrides.yaml](../config/epidemiology/local_overrides.yaml). A key is the exact relative module path. Give source, why and ops using the operation schema of [module_tuning.yaml](../config/epidemiology/module_tuning.yaml). Set expected_base to the source blob ID to restrict the override to a particular version. Rebuild both profiles. Definitions and submodule references are checked before simulation.
4. Inspect module_manifest.json for dependencies, actions, base revisions, effective hashes and evidence. A source label can document just one parameter. Unchanged clinical pathways can still encode overseas practice.

## Population, care and social conditions

* The generator assigns age and sex before birth. It combines estimated 2025 national age and sex counts with 2021 governorate counts for citizens. The model assumes age and governorate are independent conditional on sex. Counts fluctuate with sampling and survival. Non-citizen ages and regional distributions are less certain. Use `--scope total` for residents or `--scope non_omani` for expatriates. Only identifiable citizens enter citizen target comparisons in mixed runs.
* Synthea race categories carry nationality internally. Some inherited risk equations use those categories, a potential bias. Use sdoh.csv NATIONALITY for grouping. CSV patient names and labels are normalized after simulation. Native documents can retain US-specific fields, identifiers, coverage conventions and cost units.
* [Oman MOH nutrition survey 2023, Table 11, p. 38](https://www.moh.gov.om/media/fhtfl200/nutrition-related-knowledge-attitudes-and-practices-survey-2023-sultanate-of-oman.pdf) supplies weighted education and household-income bands from 1,084 Omani respondents aged 19–60. Education updates socioeconomic scores. Income bands are coupled to native income by rank. Unknown income is explicitly sampled at 18.5%. The original model income remains in model units. These marginal distributions do not establish household structure or causal relationships. The snapshot reflects the last covered time at or before the cutoff. Blank survey fields indicate an inapplicable or unavailable value.
* Food insecurity, lack of a vehicle, severe housing costs, unemployment and insurance flags use scenario probabilities. Set governorate overrides in demographics.yaml when estimates become available. The transport attendance effect defaults to zero. These attributes are snapshots, with limited longitudinal dynamics.
* [Care settings](../config/care_pathways.json) contain 40 pathways covering 95 diagnosis codes. Referral probability is evaluated per episode and role. A charted condition without a referral links to the diagnosing encounter and available clinician, with no extra appointment. The administrative medication-review reminder is excluded. Care-team rows represent episodes. Count distinct patients for coverage. Specialist schedules, referral probabilities, capacity and disease-specific effects still require local studies.
* The dashboard and localization directory distinguish recorded conditions, active diagnoses, referrals and visits. Condition prevalence counts a person once per code and stratum within the exported history. Co-occurrence counts pairs of recorded codes and has no causal interpretation. Source matches use the first SNOMED code of ConditionOnset states. Codes can be shared, and findings can appear alongside diseases. Use ground truth only for supported conditions. Keep ground truth and future events out of model features.

## Interpreting calibration results

The current [factors](../config/calibration/factors.yaml) were fitted on seeds 301 and 302 with 1,000 people per seed and one update at damping 0.65. The [historical comparison](GMF_CALIBRATION.csv) used separate seeds 303 and 304. Its weighted mean absolute error decreased from 2.985 to 2.930 percentage points, while both diabetes measures worsened. Those results predate the 2025 care network and the combined type 1 and type 2 diabetes measure. The same file holds the factors for births, visits, referrals and outpatient problems, which are fitted separately on 20 cohorts of 2,000 (seeds 401 to 420); see [use of services](UTILISATION.md).

For current results use the validation files from the run being evaluated. Compare profiles at the same population size, reference date, seed set and batch size. Review individual indicators and subgroup denominators alongside the aggregate score. See [methods](METHODS.md#7-calibration-and-validation) for the measure definitions and limits.
