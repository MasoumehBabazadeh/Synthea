# Oman synthetic EHR technical demonstration

**Scope for the chair.** This prototype generates synthetic longitudinal records for Omani nationals. It supports software integration, model input checks and scenario testing. Clinical performance in Oman, national representativeness and household costs require independent validation.

## Before the session

Extract the **entire** archive to a writable local folder. Start a terminal in the folder containing this file. The supplied archive includes the verified Synthea engine, the compiled Oman extension, source code, pinned Python dependencies, a checksum manifest and a standalone example at `rehearsal/dashboard.html`. A plain Git checkout omits the engine, dependency wheels, manifest and rehearsal files.

The rehearsed platform is 64-bit Linux on x86-64 with glibc 2.28 or later, CPython 3.12 with venv and pip, and Java 21. Install Python and Java before travel. Allow 8 GB RAM, 2 GB free disk space and a few minutes for setup and startup. The Java heap limit is 4 GB. No Java compiler is required.

### Offline Linux setup

```bash
java -version
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --no-index --find-links .wheels -r requirements-conference.txt
python -m pip check
python conference_demo.py
```

For a different OS or processor, install the dependencies online **before** the session in a Python 3.12 virtual environment using `python -m pip install -r requirements-conference.txt`. On Windows use `py -3.12 -m venv .venv` and `.venv\Scripts\python.exe` for the Python commands. These platforms require a separate rehearsal. Keep the archive intact and preserve hidden folders when copying. If the manifest fails, extract a fresh copy. To experiment with edited source, use the standard CLI in a separate working copy.

### At the lectern

Activate the prepared environment and run `python conference_demo.py`. Every run creates a new `output/conference-*` directory. The console prints the exact dashboard and audit paths. If the venue restricts scripts, the bundled rehearsal HTML contains the same example and loads without fetching external assets. If local HTML is blocked, use the bundled CSV tables and pilot report.

1. Open the printed dashboard HTML. Verify 30 living Omani nationals at 31 December 2025. Both seeds are 42. The rehearsal counted 4,351 encounters and 376 scheduled care visits across all roles. Results can depend on software versions.
2. In **Care pathways**, choose a pathway, select a role and inspect one patient. Distinguish same-clinician follow-ups from referrals. Compare lifetime activity with the last 12 months. Care differs by condition, appointment attendance and selected clinical site.
3. Inspect `specialty_coverage.csv` for mapped, unmapped and unobserved codes. The audit compares mapped primary reasons, scheduled roles, hospital eligibility, claim patients and providers. A pass establishes consistency with simulation rules only. In `specialist_events.csv`, observations labeled encounter_only have no independently verified performer.
4. Use **Localization** to inspect target differences and denominators. The 30-person demonstration is too small to estimate national prevalence. The [1,000-person pilot](docs/MINISTRY_PILOT.md) is a separate earlier CSV experiment with its own engine hashes. Its weighted error of 4.454 percentage points is an internal calibration result.

### Known findings to disclose

* In the 30-person rehearsal, 75 of 156 HbA1c results fell below 1% in one person. Raw exports retain them. The dashboard screens the latest result for prevalence and flags the anomaly. Avoid clinical evaluation of glucose control until medication effects are corrected and validated.
* All 914 expense rows had zero patient payments and premiums. Claim totals are in model units. Do not interpret them as OMR, health loss or household financial burden.
* The Annual Health Report 2025 provides aggregate workforce and service counts. Hospital eligibility and referral timing use assumptions. GPs can manage conditions and an encounter provider does not establish each prescriber or laboratory performer. The generator uses some international clinical logic and social assumptions.
* Use synthetic patient UUIDs for joins. Names and numbers may resemble real people by chance. Exclude simulation truth and future events from model inputs. Full document formats may retain upstream identifiers and demographic labels that differ from localized CSVs. A local FHIR conformance review is outstanding.
* The demonstration contains 165 observations, 13 medication starts, 29 condition onsets and 93 procedures dated after the calendar day on which the linked visit closed. Late reporting and upstream visit attribution need separate review. The specialist event extract checks time within each encounter. It is a selected subset.
* The developmental support scenario routes visits to internal medicine from age 18. This age transition requires local clinical review.
* One million records is an untested scale projection. Rehearse on this small sample. No clinical deployment or national validation is implied.

## Independent checks

On Linux, from the repository root with the environment active, use the following commands to verify archived files and run the full tests including Java integration.

```bash
sha256sum --check --quiet SHA256SUMS
export SYNTHEA_JAR="$PWD/engine/synthea-with-dependencies.jar"
export SYNTHEA_STRICT_SHA256=1
python -m pytest -q -rs
```

The checksum file detects changes after packaging. Confirm the ZIP digest separately with the sender. Tests create temporary output. The main demo never submits data or contacts a Ministry service. The engine is the upstream Synthea build 0857400, distributed with its included third-party notices. See [licensing](LICENSE), [module provenance](docs/OMAN_LOCALIZATION.md) and [care assumptions](docs/CARE_TEAMS.md).
