# Oman Synthetic EHR Pipeline (`omansynth`)

Generates longitudinal synthetic electronic health records for the **Omani
population** with [Synthea](https://github.com/synthetichealth/synthea),
using Oman-specific surveys, population data and explicit simulation assumptions.

**[Start with the Oman localization guide](docs/OMAN_LOCALIZATION.md)** for the two GMF profiles, evidence, batch commands and validation results. Both profiles cover 257 distinct upstream JSON paths and add 29 Oman modules. Some upstream definitions are disabled by policy. Many clinical parameters still require local validation.


* **Demography** - 2025 Omani age/sex pyramid (MOH Health Facts 2025 / NCSI),
  governorate & wilayat distribution, Omani names, MOH hospitals & health
  centres, MOH payer, Oman EPI immunisation schedule.
* **Cardiometabolic** - obesity/BMI, hypertension, type 2 diabetes &
  prediabetes, dyslipidaemia, CVD, CKD, tobacco - fitted to the **Oman WHO
  STEPS survey 2025 (Omani nationals)** by age band and sex.
* **Undiagnosed disease** - selected chronic conditions have an explicit
  undiagnosed phase (true onset -> detection) calibrated to Omani awareness
  rates; a ground-truth file holds the TRUE status next to the EHR record.
* **Genetics & consanguinity** - parental relationship drawn from STEPS 2025
  (47% consanguineous, 64% of them first cousins); sickle-cell, beta- and
  alpha-thalassaemia and G6PD genotypes drawn with Wright's inbreeding
  coefficient; newborn & premarital screening pathways.
* **Liver, blood, immune, mental, cancer** - MASLD, HBV (pre/post-1990
  vaccination cohorts), HCV, cirrhosis, iron-deficiency anaemia, vitamin D
  deficiency, coeliac, T1D, MS, IBD, psoriasis, RA, SLE, asthma, depression,
  anxiety, 15 cancer sites from the **Oman National Cancer Registry**.
* **Every upstream Synthea module** reviewed: kept, tuned, disabled (US-only:
  veterans, homelessness, US social-needs questionnaires...) or replaced -
  see [docs/MODULES.md](docs/MODULES.md).

**Care teams are enabled by default.** Diagnosed patients can see named nurses,
dietitians and specialist physicians during simulation. Start with
[care teams and referral settings](docs/CARE_TEAMS.md) for the 40 configured
pathways, clinical effects and joins. See [care calibration](docs/CARE_CALIBRATION.md)
for Omani staffing and attendance data, the interval experiment and its limits.

The [1,000-person Ministry pilot](docs/MINISTRY_PILOT.md) documents how the
2025 Annual Health Report informs hospital routing. It includes a reproducible
specialty audit, a scale estimate and limitations for model evaluation.
Review the HbA1c anomalies and missing out-of-pocket costs before using these
records for clinical or financial analyses.

All CSV tables are produced, including `allergies`, `careplans`, `devices`,
`imaging_studies`, `immunizations`, `procedures`, `supplies`, plus
`ground_truth_attributes.csv` / `ground_truth_conditions.csv`.

---

## Conference evaluation

Use the [conference runbook](CONFERENCE.md) and `python conference_demo.py` for a small CSV run with a fresh output directory and verified engine. The conference archive includes a precomputed dashboard. A Git clone requires a compatible engine download. The runbook lists the known clinical and financial limitations.

## Quick start

**You need:** Java 17+ and Python 3.9+. Nothing has to be compiled.

```bash
# macOS:   brew install openjdk@17 python      Ubuntu:  sudo apt install openjdk-17-jre python3-pip
java -version                                  # must say 17 or higher
git clone https://github.com/MasoumehBabazadeh/Synthea.git && cd Synthea
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m omansynth run --population 30 --seed 42 --formats all
```

That single command builds the Oman setup, runs Synthea, post-processes,
validates and writes the dashboard. Full exports can use hundreds of MB for
30 people. For large populations use `--formats csv` to retain all tables
without generating thousands of individual documents.
Run it from the repository folder; `pip install -e .` also gives you an
`omansynth` command that works from anywhere.

The first run downloads the latest Synthea release jar (~200 MB) into
`engine/` and checks the SHA-256 before installation. The release URL can change.
For existing jars, enable strict verification with `SYNTHEA_STRICT_SHA256=1`. To use a jar you already have, set
`SYNTHEA_JAR=/path/to/synthea-with-dependencies.jar`.

Output goes to `output/` (a previous completed run there can be replaced.
Use separate output directories to preserve earlier runs):

```
output/
  csv/                       native tables, care teams, referrals and ground truth
  engine.json                actual and expected SHA-256 and extension hash
  care_roster.json           network staffing totals including unused sites
  care_events.ndjson         patient-level referral and encounter IDs
  care_pathways.json         care scenario used for this run
  fhir/  json/  ccda/        R4 bundles, module histories and clinical documents
  notes/  symptoms/  text/  text_encounters/
  validation/                validation_report.md, validation_prevalence.csv,
                             validation_population_pyramid.csv
  dashboard/                 epidemiology_dashboard.html (+ .json, disease_prevalence_adults.csv)
  module_manifest.json       what was done to every module
  run_summary.json
  synthea_run.log
```

### What you need to run and what you can skip

| step | needed? | why / when |
|---|---|---|
| `python -m omansynth run` | **yes** | the only command needed to make data |
| `java/build.sh` | no | the simulation and exporter jar is prebuilt in `java/` (needs a JDK, not just a JRE) |
| `python -m omansynth calibrate` | no | factors are already fitted in `config/calibration/factors.yaml`; rerun only after changing epidemiology YAMLs |
| `python -m omansynth prepare-data` | no | `data/derived/` is committed; rerun only after editing `data/raw/` |
| `python -m omansynth build` | no | `run` builds automatically; use it only to inspect the generated modules |
| `scripts/*.py` | no | maintainer helpers (registry extraction, docs regeneration, multi-seed validation) |
| validation / dashboard / ground truth | optional | on by default; `--no-validate`, `--no-dashboard`, `--no-ground-truth` skip them |

### Where to look to change something

| I want to change... | edit | notes |
|---|---|---|
| population size, seed, dates, formats, which CSVs | `config/pipeline.yaml` or CLI flags | `python -m omansynth run --help` lists every flag with its default |
| age/sex pyramid, governorates, nationality mix | `config/epidemiology/demographics.yaml`, `data/derived/` | |
| hypertension, diabetes, obesity, smoking, CVD | `config/epidemiology/cardiometabolic.yaml` | STEPS 2025 onset curves + detection rates |
| dyslipidaemia, MASLD, vitamin D, anaemia, coeliac, PCOS... | `config/epidemiology/chronic_conditions.yaml` | schema explained at the top of the file |
| consanguinity, sickle cell, thalassaemia, G6PD | `config/epidemiology/genetics.yaml` | |
| cancer incidence | `config/epidemiology/cancers.yaml` | from the Oman National Cancer Registry |
| what happens to each upstream Synthea module | `config/epidemiology/module_tuning.yaml` | `disable`, `tune` (patch ops), or `oman` (replaced) |
| TIET-AI modules (HBV, HCV, depression, GERD...) | `config/epidemiology/vendor_modules.yaml` | Oman onset curve + undiagnosed model per module |
| vaccination schedule | `config/epidemiology/immunizations.yaml` | |
| BMI / height distribution | `config/epidemiology/anthropometry.yaml` | |
| overall level of a calibrated condition | `config/calibration/factors.yaml` | multiplies that module's whole onset curve |
| validation targets (the numbers outputs are compared against) | `config/targets.yaml` | used only by `validate`/`calibrate`, never by the simulation |
| dashboard case definitions | `omansynth/analysis/disease_definitions.py` | SNOMED/LOINC/CVX code lists |

Every value in the YAMLs carries its source and evidence tier (A = Oman official, B = Oman peer-reviewed,
C = GCC/MENA, D = assumption). [docs/PARAMETERS.md](docs/PARAMETERS.md) lists them all.

### Where are the modules?

The Java [care module](java/src/main/java/om/synthea/care/CareModule.java)
runs alongside the stock and locally generated disease modules. Edit
[care_pathways.json](config/care_pathways.json) to change referral rules.

The default profile prefers Synthea. Use `--module-source tietai` for the TIET-AI definitions at 71 differing shared paths. Both use the Java engine. Start with `--formats csv` for longitudinal records including sdoh.csv. The dashboard shows module provenance, code-level coverage, care history and available comparisons with Omani targets.

Modules come from three places and are combined at build time:

1. **Upstream Synthea modules** come from the engine and verified archives under `modules/vendor/gmf`. Each one is
   kept, tuned or disabled according to `config/epidemiology/module_tuning.yaml`.
2. **Vendored TIET-AI modules:** `modules/vendor/tietai/*.json` (15 files, unmodified,
   Apache-2.0). Oman onset values are applied from `vendor_modules.yaml`.
3. **Oman modules generated from the YAMLs** (`oman_*.json`: genetics, chronic
   conditions, cancers, lifestyle, body weight) by `omansynth/build/templates.py`,
   `genetics.py` and `cancer.py`. They exist only after a build.

To see the final JSON of every module that differs from upstream (tuned,
replaced, generated or vendored), exactly as Synthea receives it, run
`python -m omansynth build` and open `build/manual/modules/`. Upstream modules
that are kept unchanged are read from the jar. After a `run` the
same files are in `build/run_<scope>_<seed>_<hash>/modules/`. Each run's
`module_manifest.json` records what was done to each module, and
[docs/MODULES.md](docs/MODULES.md) summarizes the default inventory.

### Common options

| option | meaning | default |
|---|---|---|
| `-p/--population N` | number of living patients | 1000 |
| `-s/--seed N` | random seed (reproducible) | 2025 |
| `--scope omani\|non_omani\|total` | Omani nationals, expatriates or whole resident population | omani |
| `--formats csv` / `--formats all` / `--formats csv fhir` | export formats including notes, symptoms, JSON history, CSV, text, FHIR R4 and C-CDA | all |
| `--no-care-teams` | disable specialist simulation | care teams enabled |
| `--csv-files patients conditions ...` | keep only some CSV tables | all |
| `--reference-date YYYYMMDD` | ages anchored and simulation stopped here | 20251231 |
| `--include-deceased` | also export patients who died | off |
| `--years-of-history N` | keep only the last N years of records (0 = whole life) | 0 |
| `--output-dir DIR` | output folder | output |
| `--java-heap 8g` | Java memory; raise for 20,000+ patients | 4g |
| `--no-ground-truth`, `--no-validate`, `--no-dashboard` | skip optional steps | all on |

All defaults live in [config/pipeline.yaml](config/pipeline.yaml).

### Other commands

```bash
python -m omansynth validate  --csv output/csv          # re-run validation on any output
python -m omansynth dashboard --csv output/csv          # epidemiological check dashboard (HTML)
python -m omansynth build                               # only write overlay + modules to build/manual/ (inspection)
python -m omansynth calibrate -p 4000 --iterations 2    # refit calibration factors
python -m omansynth prepare-data                        # re-derive the 2025 population pyramid
python scripts/generate_docs.py                         # regenerate docs/PARAMETERS.md & MODULES.md
bash java/build.sh                                      # rebuild the simulation and exporter jar
```

Several datasets for averaging: run with different seeds, e.g.
`for s in 1 2 3 4 5; do python -m omansynth run --formats csv -p 5000 -s $s --output-dir output/seed_$s; done`.

### Validation snapshot before specialist simulation

Three independent datasets of 4,000 living Omani patients (seeds 1-3) against
116 age-sex-specific targets (STEPS 2025 Omani, MOH, Cancer Registry,
genetic surveys): weighted mean absolute error **2.0-2.3 percentage points**,
mean absolute error 1.6 pp, median 1.1 pp; population pyramid within ~0.3 pp
in every 5-year band.  Full tables: [docs/VALIDATION.md](docs/VALIDATION.md).
The original `examples/sample_200_patients/` contains 198 exported patients.
These historical results predate the care module. Validate new populations
against the targets before making prevalence comparisons.

### Care and population dashboard

With CSV and dashboards enabled, each individual run writes `output/dashboard/epidemiology_dashboard.html`. It is one
self-contained file that works offline. Filter visits by pathway, period, role and patient. The dashboard shows
referrals, missed attempts, results, costs and type 2 diabetes dietitian reach.
Clinical measures use the exported records. The benchmark panel also uses the
network roster, engine metadata and labeled external comparisons. Older CSV
exports without care tables retain the epidemiology views.
It can be run on any Synthea CSV folder:

```bash
python -m omansynth dashboard --csv output/seed_3/csv --out reports/seed_3.html \
       --reference-date 20251231   # defaults to the saved run date, then latest encounter
```

It contains:
* **Demographics:** KPIs, the population pyramid, broad age groups, governorates, wilayats, nationality and marital status.
* **Adult (18+) diagnosed prevalence:** about 70 conditions in 7 groups (cardiometabolic, liver, blood/haemoglobinopathies, immune/allergy/respiratory, mental/neurological, cancer, other chronic). Each shows Wilson 95% CIs, men vs women, four age bands and active vs ever, with a sortable, filterable table.
* **Age-specific profile** for any indicator.
* **Measured risk factors** from each adult's latest observation: BMI classes, raised BP, HbA1c, cholesterol and smoking, plus the BMI distribution and mean BMI/SBP by age and sex.
* **True vs recorded prevalence (% undiagnosed)** from the ground truth.
* **Children:** immunisation coverage and paediatric conditions; also utilisation and allergies.
* **Case definitions:** the SNOMED/LOINC/CVX codes used, defined in `omansynth/analysis/disease_definitions.py`.

The same numbers are written as JSON (and the disease table as CSV) next to the
HTML, so several seeds can be averaged.

---

## How it works

```
config/*.yaml  data/raw (official tables)
      |                 |
      v                 v
 omansynth.build  ------------------------------------------------------
   overlay.py      geography, names, providers, payers, EPI, biometrics -> build/.../overlay (classpath)
   modules.py      upstream modules  -> disable / tune (patching.py) / structural patch (stock_patches.py)
                   + generated modules (templates.py, genetics.py, cancer.py)
                   + vendored TIET-AI modules with Oman onset      -> build/.../modules (-d)
   properties.py   synthea.properties (exports, ground-truth attributes)
      |
      v
 Synthea + java/oman-synthea-ext.jar (care module and patient exporters)
      |
      v
 postprocess.py (nationality labels, tidy ground truth) -> analysis/validate.py (report)
                                                         -> analysis/dashboard.py (HTML check)
```

The extension loads Oman resources ahead of the upstream jar on the classpath.
The generator loads local disease modules and adds a patient-specific care
module before the first simulation step. See [care teams](docs/CARE_TEAMS.md).

* [docs/METHODS.md](docs/METHODS.md) - methodology, data sources, evidence tiers, limitations
* [docs/PARAMETERS.md](docs/PARAMETERS.md) - every parameter with its source (generated)
* [docs/MODULES.md](docs/MODULES.md) - every module and what was done to it (generated)
* [docs/VALIDATION.md](docs/VALIDATION.md) - multi-seed validation results
* [docs/translations/](docs/translations/) - English translations of the Arabic source documents

## Repository layout

```
config/            pipeline.yaml, targets.yaml, epidemiology/*.yaml, calibration/factors.yaml
data/raw/          numbers extracted from the official documents (STEPS 2025, MOH, NCSI, cancer registry)
data/derived/      2025 Omani population pyramid
data/reference/    wilayats, MOH hospitals, Omani names, expatriate age structure
modules/vendor/    upstream GMF lock, verified variants and 15 TIET-AI additions
omansynth/         Python package (build/, analysis/, data_prep/, pipeline, cli)
java/              care simulation and exporters (source + prebuilt jar)
scripts/           data extraction & documentation helpers
tests/             unit tests (pytest)
docs/              methods, parameters, modules, validation, translations
```

## Licence & attribution
Pipeline code: Apache-2.0.  Synthea (MITRE) and TIET-AI PySynthea modules are
Apache-2.0.  All patients are synthetic.
