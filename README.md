# Oman synthetic EHR pipeline

OmanSynth generates longitudinal synthetic health records with [Synthea](https://github.com/synthetichealth/synthea). The default population is Omani nationals living on 31 December 2025. Records include diagnoses, encounters, medications, observations, social indicators and simulated care teams.

Every encounter is attributed to one of the 273 institutions of the Ministry of Health, a clinic and a clinician, using the clinics, beds and posts of the MOH Annual Health Report 2025. Births, clinic visits, referrals, dialysis and everyday outpatient problems are fitted to the same report per Omani national. See [the care network](docs/CARE_NETWORK.md) and [use of services](docs/UTILISATION.md) for the rules, the comparison with the report and what does not fit.

Use these records to test data pipelines and model behaviour under stated assumptions. Population representativeness and clinical performance require independent validation. Review the [known limitations](docs/METHODS.md#8-known-limitations) before interpreting clinical or financial results.

## Generate a small cohort

Use Java 17 or later and Python 3.9 or later. The commands below use a Unix shell. The repository includes the compiled Oman extension. The first run downloads the Synthea engine, about 200 MB.

```bash
git clone https://github.com/MasoumehBabazadeh/Synthea.git
cd Synthea
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
java -version
export SYNTHEA_STRICT_SHA256=1
python -m omansynth run -p 50 -s 42 --output-dir output/sample --reference-date 20261213
```

The engine URL tracks an upstream release that can change. New downloads must match the SHA-256 in [pipeline.yaml](config/pipeline.yaml). Strict mode checks existing files too. If the download changes, set `SYNTHEA_JAR` to the absolute path of a matching JAR.

Open `output/sample/dashboard/epidemiology_dashboard.html` in a browser. The dashboard works offline. Use a new output directory for each run you want to keep. Reusing a completed run directory can replace its contents.

| Output under `output/sample/` | What to inspect |
|---|---|
| `run_summary.json`, `engine.json` | Population, seeds, quality warnings and engine checksums |
| `csv/` | Patient histories, care teams, referrals, claims, social indicators and simulation truth |
| `care_pathways.json`, `care_roster.json` | Referral rules, specialty assignments and synthetic staffing |
| `care_network.json`, `csv/encounter_services.csv`, `csv/facility_clinics.csv` | Institutions, clinics and posts used, and the clinic and routing rule of every encounter |
| `localization/`, `module_manifest.json` | Recorded codes, co-occurrence and module provenance |
| `validation/` | Row-level errors and review flags, plus optional comparisons with Omani targets: prevalence, `care_delivery.csv` (clinic use by type, specialty and institution) and `utilisation.csv` (visits, births, referrals and episodes per person) against the MOH report |
| `synthea_run.log` | Engine output and errors |

## Configure a run

Run `python -m omansynth run --help` for options. The [default configuration](config/pipeline.yaml) requests 1,000 living patients and all export formats. Use `--formats csv` to limit storage. The full export adds FHIR R4, C-CDA, native JSON, clinical notes, symptoms and text files.

| Option | Effect |
|---|---|
| `-p N`, `-s SEED`, `--clinician-seed SEED` | Set living population, population seed and provider seed. An explicit population seed also sets the provider seed unless overridden. |
| `--scope omani`, `--scope non_omani`, `--scope total` | Select citizens, expatriates or all residents. Citizen targets apply only to identifiable Omani nationals. |
| `--reference-date YYYYMMDD`, `--include-deceased` | Set the simulation cutoff and optionally export people who died. |
| `--module-source tietai` | Prefer TIET-AI definitions for shared modules. Both profiles use the Java engine. |
| `--batch-size N` | Split a run into partitions. Use full CSV tables and a fresh directory. See [batch generation](docs/OMAN_LOCALIZATION.md#run). |
| `--no-care-teams` | Disable the Oman care module. |
| `--no-ground-truth`, `--no-validate`, `--no-dashboard` | Skip selected outputs. |

Keep all CSV tables and the default full history for longitudinal joins. Join events by patient UUID and encounter ID within each partition. Civil numbers can collide. The [care guide](docs/CARE_TEAMS.md) explains the tables and specialty audit.

## Inspect results and run tests

CSV generation checks individual records before any optional table filtering. A blocking error stops the run and preserves the CSVs and report for inspection. `--no-validate` skips only the prevalence comparison. Review `validation/quality_summary.json` and `validation/quality_issues.csv` even when the run succeeds.

Use `audit` to check an existing run, batch or CSV directory. It reads the saved cutoff or defaults to 31 December 2025. Use `--reference-date YYYYMMDD` for a different snapshot and `--out DIR` to keep a separate report. Exit code 1 indicates errors. Batch reports include separate issue lists for each partition. See [check definitions and limitations](docs/METHODS.md#7-calibration-and-validation).

```bash
python -m omansynth audit output/sample
python -m omansynth validate --csv output/sample/csv
python -m omansynth dashboard --csv output/sample/csv
python scripts/specialty_coverage.py output/sample > output/sample/specialty_coverage.csv
python scripts/plausibility_checks.py output/sample
```

For the full test suite, set `SYNTHEA_JAR` to the engine used above. The following path assumes the default download location.

```bash
python -m pip install pytest
export SYNTHEA_JAR="$PWD/engine/synthea-with-dependencies.jar"
python -m pytest -q -rs
```

## Documentation

* [Population, social indicators and module profiles](docs/OMAN_LOCALIZATION.md)
* [Methods, calibration and limitations](docs/METHODS.md)
* [Care pathways, lead specialties and event attribution](docs/CARE_TEAMS.md)
* [Care network: institutions, clinics, posts and routing](docs/CARE_NETWORK.md)
* [Use of services: births, visits, referrals and outpatient problems fitted to the MOH report](docs/UTILISATION.md)
* [Data sources](docs/DATA_SOURCES.md) and [English translations](docs/translations/README.md)
* [Selected parameters](docs/PARAMETERS.md) and [module inventory](docs/MODULES.md)

## Maintenance

The [epidemiology settings](config/epidemiology/) define the population and disease models. [Care pathways](config/care_pathways.json) control simulated referrals and visits. [The care network](config/care_delivery.yaml) and its [routing tables](config/care_routing/) decide the clinic, institution and clinician of every encounter. [Targets](config/targets.yaml) define comparisons and calibration measures. Running `python -m omansynth calibrate` changes the [fitted factors](config/calibration/factors.yaml).

To inspect the default build and regenerate both reference tables, run the following from the repository root.

```bash
python -m omansynth build
python scripts/generate_docs.py build/manual/module_manifest.json
```

Refit the use of services after changing the care network, the pathways or the outpatient modules. One round on 20 cohorts of 2,000 takes about 12 minutes with six workers. See [use of services](docs/UTILISATION.md) for the factors and their limits.

```bash
python -m omansynth calibrate-utilisation -p 2000 --seeds $(seq 401 420) --workers 6
```

Use `python -m omansynth prepare-data` to regenerate the population pyramid after changing its source tables. Rebuild the extension with `bash java/build.sh` after Java source changes. This step requires a JDK.

The [example](examples/sample_200_patients/) contains 200 synthetic Omani nationals generated with seed 42 and CSV output. The repository compresses `claims_transactions.csv` with gzip to save space. The specialty audit reads it directly. Regenerate older cohorts to use the current simulation assumptions.

## Licence

The pipeline uses the [Apache 2.0 licence](LICENSE). See the [software sources](docs/DATA_SOURCES.md#software) for upstream revisions and attribution.
