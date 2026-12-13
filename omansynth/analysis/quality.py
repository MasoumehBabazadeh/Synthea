"""Review indicators on full CSV exports. Keep original clinical values intact."""
from pathlib import Path

import pandas as pd


def screen(csv_dir: Path) -> dict:
    flagged, readings, people = 0, 0, set()
    for chunk in pd.read_csv(csv_dir / "observations.csv", dtype=str,
                             usecols=["PATIENT", "CODE", "VALUE"], chunksize=100_000):
        hb = chunk[chunk.CODE == "4548-4"]
        low = pd.to_numeric(hb.VALUE, errors="coerce") < 1
        flagged += int(low.sum())
        people.update(hb.loc[low, "PATIENT"])
        readings += len(hb)
    amounts = pd.read_csv(csv_dir / "patient_expenses.csv",
                          usecols=["HEALTHCARE_EXPENSES", "INSURANCE_COSTS"])
    warnings = ["Synthetic data for technical evaluation. Clinical performance requires independent validation.",
                "Claim costs use model units. Household spending in OMR cannot be inferred."]
    if flagged:
        warnings.append("HbA1c below 1% detected. Raw exports retain these results. "
                        "Exclude this model from clinical glucose-control evaluation.")
    if len(amounts) and amounts.eq(0).all().all():
        warnings.append("Every patient expense and insurance cost in this export is zero.")
    return dict(hba1c_readings=readings, hba1c_below_one_percent=flagged,
                hba1c_patients_flagged=len(people), patient_expense_rows=len(amounts),
                warnings=warnings)
