# Vendored modules - TIET-AI/tietai-synthea (PySynthea)

These 15 Generic Module Framework files are copied unmodified from
https://github.com/TIET-AI/tietai-synthea (commit 0e8e593, 2026-11-28,
`src/synthea/resources/modules/`), licensed under the Apache License 2.0.

They add conditions that upstream Java Synthea does not model (chronic
hepatitis B/C, cirrhosis, MDD, GAD, bipolar disorder, GERD, glaucoma, IBD,
migraine, multiple sclerosis, Parkinson's disease, pneumonia, prostate
cancer, psoriasis).  The Oman pipeline never edits these files: at build time
their generic onset block (`Initial` -> `Onset_Age_*`) is replaced by an
Oman age/sex/cohort-specific onset model plus an undiagnosed phase
(`config/epidemiology/vendor_modules.yaml`); every downstream clinical state
is kept as authored.
