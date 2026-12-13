# Oman population and disease simulation

Use this generator to test software, data pipelines and model behaviour under stated scenarios. Clinical performance and population representativeness require independent validation with the Oman Ministry of Health. The default reference date is 31 December 2025. The default population is Omani nationals.

## Run

Use Java 17+ and install the Python requirements from the repository root. The extension JAR is included. To rebuild it against a compatible engine, set SYNTHEA_JAR to its absolute path and run `bash java/build.sh`.

```bash
python -m omansynth run -p 1000 -s 305 --formats csv --output-dir output/omani
python -m omansynth run -p 500 -s 306 --module-source tietai --formats csv --output-dir output/alternate
python -m omansynth run -p 30 -s 42 --formats all --output-dir output/documents
python -m omansynth run -p 100000 -s 5000 --scope omani --formats csv --batch-size 1000 --no-dashboard --output-dir output/large
```

Batch mode requires a fresh directory and full CSV tables. It holds the clinician seed constant, increments the population seed per partition and checks for duplicate patient UUIDs on disk. Use patient Id for joins. Civil numbers are synthetic labels that can collide. Keep provider and facility tables scoped to their partition. Each partition contains its own module manifest, SDOH, disease and care outputs. The root batches.json tracks completion and the root validation CSV pools each target using its eligible denominator. Changing partition size changes the sample. Budget storage from a small trial. The example 1,000-person CSV directory occupied approximately 766 MiB uncompressed. A full 100,000-person run has yet to be tested.

## What the two profiles cover

The [Synthea revision](https://github.com/synthetichealth/synthea/tree/0857400eacbbecc5a67c7d05740efa227d22db39/src/main/resources/modules) has 242 JSON paths and the [TIET-AI revision](https://github.com/TIET-AI/tietai-synthea/tree/e0977c49e6c8d4063e501d49d5ef3dd81953f1ac/src/synthea/resources/modules) has 256. Their union contains 257 paths, including submodules. Of 241 shared paths, 170 files are identical and 71 differ. The source option selects one definition per shared path. Both profiles include all 15 TIET-AI additions and Synthea's additional scoliosis module. An upstream version difference may be superseded by a local override.

Both use Synthea's Java Generic Module Framework (GMF), clinical core and lifecycle. The TIET-AI option imports its JSON definitions. It does not run TIET-AI's Python engine, reproduce its core algorithms or include its separate plug-ins. Module availability does not guarantee execution of every state or clinical equivalence. The catalog inventories GMF definitions separately from Java core logic.

1. The resolver checks Git blob IDs against [catalog.json](../modules/vendor/gmf/catalog.json). Unmodified sources come from the engine, the 15 vendored JSON files and two ZIP archives of raw upstream variants. Archive entries are relative to the source directories linked above. To restore an entry, copy the original bytes at its pinned revision and path and run the source lock test. Unresolved differences fail the build.
2. Apply the existing exclusion, tuning, structural, onset and diagnosis rules. The tested build retained 197 upstream files, tuned 23, structurally changed 8, added 14 TIET-AI modules with local onset and one with original onset, and disabled 14 upstream definitions. It also generated 29 Oman modules. The test engine supplied an extra hereditary module which was disabled to avoid duplication. The extension adds one care module.
3. To add a new parameter, use [local_overrides.yaml](../config/epidemiology/local_overrides.yaml). A key is the exact relative module path. Give source, why and ops using the operation schema of [module_tuning.yaml](../config/epidemiology/module_tuning.yaml). Set expected_base to the source blob ID to restrict the override to a particular version. Rebuild both profiles. Definitions and submodule references are checked before simulation.
4. Inspect module_manifest.json for dependencies, actions, base revisions, effective hashes and evidence. A source label can document just one parameter. Unchanged clinical pathways can still encode overseas practice.

## Population, care and social conditions

* The generator assigns age and sex before birth. It combines estimated 2025 national age and sex counts with 2021 governorate counts for citizens. The model assumes age and governorate are independent conditional on sex. Counts fluctuate with sampling and survival. Non-citizen ages and regional distributions are less certain. Use `--scope total` for residents or `--scope non_omani` for expatriates. Only identifiable citizens enter citizen target comparisons in mixed runs.
* Synthea race categories carry nationality internally. Some inherited risk equations use those categories, a potential bias. Use sdoh.csv NATIONALITY for grouping. CSV patient names and labels are normalized after simulation. Native documents can retain US-specific fields, identifiers, coverage conventions and cost units.
* [Oman MOH nutrition survey 2023, Table 11, p. 38](https://www.moh.gov.om/media/fhtfl200/nutrition-related-knowledge-attitudes-and-practices-survey-2023-sultanate-of-oman.pdf) supplies weighted education and household-income bands from 1,084 Omani respondents aged 19–60. Education updates socioeconomic scores. Income bands are coupled to native income by rank. Unknown income is explicitly sampled at 18.5%. The original model income remains in model units. These marginal distributions do not establish household structure or causal relationships. The snapshot reflects the last covered time at or before the cutoff. Blank survey fields indicate an inapplicable or unavailable value.
* Food insecurity, lack of a vehicle, severe housing costs, unemployment and insurance flags use scenario probabilities. Set governorate overrides in demographics.yaml when estimates become available. The transport attendance effect defaults to zero. These attributes are snapshots, with limited longitudinal dynamics.
* [Care settings](../config/care_pathways.json) contain 40 pathways covering 95 diagnosis codes. Referral probability is evaluated per episode and role. A charted condition without a referral links to the diagnosing encounter and available clinician, with no extra appointment. The administrative medication-review reminder is excluded. Care-team rows represent episodes. Count distinct patients for coverage. Specialist schedules, referral probabilities, capacity and disease-specific effects still require local studies.
* The dashboard and localization directory distinguish recorded conditions, active diagnoses, referrals and visits. Condition prevalence counts a person once per code and stratum within the exported history. Co-occurrence counts pairs of recorded codes and has no causal interpretation. Source matches use the first SNOMED code of ConditionOnset states. Codes can be shared, and findings can appear alongside diseases. Use ground truth only for supported conditions. Keep ground truth and future events out of model features.

## Historical calibration and verification

The comparisons below predate the 2025 hospital routing update and the use of both type 1 and type 2 truth flags for total diabetes. See the [Ministry pilot](MINISTRY_PILOT.md) for current results.

The [paired comparison](GMF_CALIBRATION.csv) reports percentages and absolute percentage-point errors for 116 target cells across 25 indicators. Several targets overlap. Data sources and weights are in [targets.yaml](../config/targets.yaml). Reproduce the initial factors from commit 0b3a45c. Fit one damped update (0.65) with 1,000 Omani patients per seed, 301 and 302. Eight factors changed. Compare both parameter sets on seeds 303 and 304 with the same sizes. Pool within each cell using denominators, then average absolute errors using the configured weights.

| Comparison | Previous | Selected |
|---|---:|---:|
| Weighted mean absolute error, percentage points | 2.985 | 2.930 |
| Total diabetes mean absolute error, percentage points | 2.403 | 3.279 |
| Diagnosed diabetes mean absolute error, percentage points | 3.034 | 3.665 |

The small composite improvement motivated selecting the new factors. Diabetes worsened on these seeds. No significance or external validity is established. The TIET-AI variant uses the same factors and needs separate fitting before use in a comparative study.

| Fresh run | Living | Weighted error (pp) | Recorded codes | Specialist visits over lifetime |
|---|---:|---:|---:|---:|
| Synthea, seed 305 | 1,000 | 3.884 | 237 | 9,480 |
| TIET-AI, seed 306 | 500 | 4.579 | 223 | 3,558 |

Different samples and sizes prevent a head-to-head ranking. In the first sample, all 58 patients with charted type 2 diabetes had a dietitian visit, reflecting the default universal referral scenario. Annual outpatient volume was 4.75 visits per person. Lifetime attendance was 75.69%. See [the original care study](CARE_CALIBRATION.md) for proxy definitions.

The local test engine had SHA-256 `3ddc7251775c97d48d960dfccb0b5103468fe66403059ead3895f1f57b44f5d4`. Its bytecode differs from the expected distribution by checksum. Eight module source files were restored from the pinned revision before applying local changes. For release testing set `SYNTHEA_STRICT_SHA256=1` and point SYNTHEA_JAR to a file matching [pipeline.yaml](../config/pipeline.yaml). A moving upstream download may fail verification. Run `python -m pytest -q` with SYNTHEA_JAR set to include native integration tests.

Before a ministry evaluation, freeze the build and cohort definition, agree on tolerances, then compare independent local data for incidence, diagnosis delays, joint disease patterns, tests, prescriptions, referral completion, missing data and outcomes by subgroup. Separate synthetic stress tests from any clinical performance claims.
