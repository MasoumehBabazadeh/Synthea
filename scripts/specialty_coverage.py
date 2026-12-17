"""Audit a complete OmanSynth CSV run or batch and print one row per code.

Usage: python scripts/specialty_coverage.py output/cohort > coverage.csv
"""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sys

import pandas as pd

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from omansynth.analysis.quality import valid_hba1c


def partitions(root):
    manifest = root / "batches.json"
    if not manifest.exists():
        return [root]
    report = json.loads(manifest.read_text())
    if report["status"] != "complete" or report["living"] != report["requested_living"]:
        raise ValueError("Use a completed batch with verified patient counts")
    return [root / part["folder"] for part in report["partitions"]]


def linked_events(part, links, writer):
    """Export a conservative review set without inventing individual event authors."""
    by_id = {row.Index: row for row in links.itertuples()}
    for name in ("conditions", "medications", "observations", "procedures"):
        when = "DATE" if name == "observations" else "START"
        columns = [when, "PATIENT", "ENCOUNTER", "CODE"]
        if name in ("medications", "procedures"):
            columns.append("REASONCODE")
        if name == "observations":
            columns.extend(["VALUE", "UNITS"])
        for chunk in pd.read_csv(part / "csv" / (name + ".csv"), usecols=columns, dtype=str,
                                 keep_default_na=False, chunksize=100_000):
            subset = chunk[chunk.ENCOUNTER.isin(links.index)]
            for event in subset.itertuples():
                visit = by_id[event.ENCOUNTER]
                if event.PATIENT != visit.PATIENT:
                    raise ValueError(f"Patient mismatch in {part}/{name}")
                # Synthea exports date-only condition onset and UTC instants for other events.
                stamp = getattr(event, when)
                if not stamp or not visit.START[:len(stamp)] <= stamp <= visit.STOP[:len(stamp)]:
                    continue
                if name == "conditions":
                    if event.CODE != visit.CODE:
                        continue
                    evidence = "diagnosis"
                elif name == "observations":
                    if event.CODE == "29299-5":
                        continue
                    if event.CODE == "4548-4" and not valid_hba1c(event.VALUE, event.UNITS):
                        continue
                    evidence = "encounter_only"
                else:
                    if event.REASONCODE != visit.CODE:
                        continue
                    evidence = "indication"
                writer.writerow([part.name, event.PATIENT, visit.TEAM, visit.CODE, event.ENCOUNTER,
                                 visit.PROVIDER, visit.SPECIALITY, visit.ORGANIZATION, name,
                                 event.Index + 1, event.CODE, stamp, evidence])


def at_least_18(start, birth):
    """Completed birthdays on the UTC encounter date, using ISO date columns."""
    if birth.isna().any() or birth.eq("").any():
        raise ValueError("Missing date of birth for encounter")
    years = start.str[:4].astype(int) - birth.str[:4].astype(int)
    return (years > 18) | ((years == 18) & (start.str[5:10] >= birth.str[5:10]))


def summarize(root, writer=None):
    parts = partitions(root)
    config = json.loads((parts[0] / "care_pathways.json").read_text())
    specialty = {code: path["lead_specialty"] for path in config["pathways"]
                 for code in path["codes"]}
    pathway = {code: path["name"] for path in config["pathways"] for code in path["codes"]}
    roles = {(code, v["role"], v["specialty"]) for path in config["pathways"]
             for code in path["codes"] for v in path["visits"]}
    adults = {code: path["adult_visit"] for path in config["pathways"]
              if path.get("adult_visit") for code in path["codes"]}
    roles.update((code, v["role"], v["specialty"]) for code, v in adults.items())
    adult_lead = {code: visit["specialty"] for code, visit in adults.items()}
    for lead, codes in config["encounter_specialties"].items():
        for code in codes:
            specialty[code] = lead
            pathway[code] = "Direct service"

    # The care network places every visit (docs/CARE_NETWORK.md): the clinics of each
    # institution, and the clinician a patient meets when the clinic of the lead specialty is
    # replaced by another (a child at the paediatric clinic, the nearest general clinic).
    network = json.loads((parts[0] / "care_network.json").read_text())
    titles = network["titles"]
    offered = {(f["name"], network["services"][s]["specialty"])
               for f in network["facilities"] for s in f["services"]}
    labels = {}
    counts = defaultdict(Counter)
    for part in parts:
        if json.loads((part / "care_pathways.json").read_text()) != config:
            raise ValueError(f"Care settings differ in {part}")

        def table(name, columns):
            return pd.read_csv(part / "csv" / (name + ".csv"), usecols=columns.split(),
                               dtype=str, keep_default_na=False)

        def indexed_table(name, columns):
            frame = table(name, "Id " + columns).set_index("Id")
            if not frame.index.is_unique:
                raise ValueError(f"Duplicate {name} ID in {part}")
            return frame

        dx = table("conditions", "PATIENT SYSTEM CODE DESCRIPTION ENCOUNTER")
        dx = dx[dx.SYSTEM.str.contains("snomed", case=False)]
        labels.update(zip(dx.CODE, dx.DESCRIPTION))
        for code, n in dx.groupby("CODE").PATIENT.nunique().items():
            counts[code]["diagnosed"] += n
        orders = table("referrals", "PATIENT REASONCODE ORDER_KIND")
        visits = table("specialist_visits", "PATIENT REASONCODE ENCOUNTER PROVIDER ROLE SPECIALITY")
        substitute = visits.ROLE.eq(visits.SPECIALITY.map(titles).fillna(visits.SPECIALITY))
        named = visits[~substitute]
        if set(zip(named.REASONCODE, named.ROLE, named.SPECIALITY)) - roles:
            raise ValueError(f"Unconfigured care role for referral reason in {part}")
        for code, group in orders.groupby("REASONCODE"):
            counts[code]["ordered"] += group.PATIENT.nunique()
            counts[code]["follow_up"] += int((group.ORDER_KIND == "follow_up").sum())
        for code, group in visits.groupby("REASONCODE"):
            counts[code]["seen"] += group.PATIENT.nunique()
            counts[code]["visits"] += len(group)

        staff = indexed_table("providers", "SPECIALITY ORGANIZATION")
        sites = indexed_table("organizations", "NAME")
        enc = indexed_table("encounters", "PATIENT START STOP REASONCODE REASONDESCRIPTION ENCOUNTERCLASS "
                            "PROVIDER ORGANIZATION")
        enc["specialty"] = enc.PROVIDER.map(staff.SPECIALITY)
        if (not enc.PROVIDER.map(staff.ORGANIZATION).eq(enc.ORGANIZATION).all()
                or not enc.ORGANIZATION.isin(sites.index).all()):
            raise ValueError(f"Encounter clinician or facility mismatch in {part}")
        for name in ("claims", "claims_transactions"):
            path = part / "csv" / (name + ".csv")
            if not path.exists() and path.with_suffix(".csv.gz").exists():
                path = path.with_suffix(".csv.gz")
            for chunk in pd.read_csv(path, dtype=str,
                                     usecols=["PATIENTID", "PROVIDERID", "APPOINTMENTID"],
                                     keep_default_na=False, chunksize=100_000):
                if not (chunk.PATIENTID.eq(chunk.APPOINTMENTID.map(enc.PATIENT))
                        & chunk.PROVIDERID.eq(chunk.APPOINTMENTID.map(enc.PROVIDER))).all():
                    raise ValueError(f"Patient or clinician mismatch in {part}/{name}")
        patients = indexed_table("patients", "BIRTHDATE")
        adult = at_least_18(enc.START, enc.PATIENT.map(patients.BIRTHDATE))

        def expected(codes, encounter_ids):
            primary = codes.map(specialty)
            if not adult_lead:
                return primary
            replace = codes.isin(adult_lead) & encounter_ids.map(adult).eq(True)
            return primary.where(~replace, codes.map(adult_lead))

        # A secondary diagnosis can be recorded during another service's visit.
        # Measure that difference across all settings without changing the record.
        dx_lead = dx.ENCOUNTER.map(enc.specialty).eq(expected(dx.CODE, dx.ENCOUNTER))
        for code, group in dx.groupby("CODE"):
            counts[code]["dx_rows"] += len(group)
            counts[code]["dx_lead"] += int(dx_lead.loc[group.index].sum())
        linked = enc.loc[visits.ENCOUNTER]
        for field in ("PATIENT", "PROVIDER", "REASONCODE"):
            if not (linked[field].to_numpy() == visits[field].to_numpy()).all():
                raise ValueError(f"Referral encounter {field} mismatch in {part}")
        if not (linked.specialty.to_numpy() == visits.SPECIALITY.to_numpy()).all():
            raise ValueError(f"Referral clinician specialty mismatch in {part}")
        age_routed = visits.REASONCODE.isin(adults) & visits.SPECIALITY.isin(
            {specialty[c] for c in adults} | set(adult_lead.values()))
        matches = visits.SPECIALITY.eq(expected(visits.REASONCODE, visits.ENCOUNTER))
        if (age_routed & ~matches).any():
            raise ValueError(f"Incorrect age-specific scheduled specialty in {part}")
        # Every clinician works at an institution of the network that has such a clinic.
        for role in config["specialty_clinics"]:
            selected = enc[enc.specialty == role]
            if not all((name, role) in offered for name in selected.ORGANIZATION.map(sites.NAME).unique()):
                raise ValueError(f"Unlisted clinic for {role} in {part}")

        # The network sends a visit for a mapped reason to general practice or to the clinic
        # that owns the problem (shares fitted to the report). Direct visits are those the
        # lead specialty handled; the others are counted as visits for the reason only.
        reason = enc[enc.ENCOUNTERCLASS.isin(["ambulatory", "outpatient", "virtual"])
                     & enc.REASONCODE.isin(specialty) & ~enc.index.isin(visits.ENCOUNTER)]
        direct = reason[reason.specialty.eq(expected(reason.REASONCODE, reason.index.to_series()))]
        for code, n in reason.REASONCODE.value_counts().items():
            counts[code]["reason_visits"] += int(n)
        if writer is not None:
            bridge = table("care_team_encounters", "PATIENT TEAM CODE ENCOUNTER PROVIDER SPECIALITY")
            links = bridge.drop_duplicates("ENCOUNTER", keep=False).set_index("ENCOUNTER")
            base = enc.loc[links.index]
            if not (links.PATIENT.eq(base.PATIENT) & links.PROVIDER.eq(base.PROVIDER)
                    & links.SPECIALITY.eq(base.specialty)).all():
                raise ValueError(f"Incorrect care team encounter in {part}")
            matched = links.SPECIALITY.eq(expected(links.CODE, links.index.to_series()))
            same_reason = base.REASONCODE.eq("") | base.REASONCODE.eq(links.CODE)
            eligible = links[matched & same_reason].join(base[["START", "STOP", "ORGANIZATION"]])
            linked_events(part, eligible, writer)
        for code, group in direct.groupby("REASONCODE"):
            counts[code]["direct"] += len(group)
            labels.setdefault(code, group.REASONDESCRIPTION.iloc[0])

        # Count events once per encounter reason. These are visit associations,
        # not proof of the indication for a prescription or the lab performer.
        selected = pd.concat([direct, linked], verify_integrity=True)
        for name in ("medications", "observations", "procedures"):
            columns = ["PATIENT", "ENCOUNTER", "CODE"]
            if name == "medications":
                columns.append("REASONCODE")
            for chunk in pd.read_csv(part / "csv" / (name + ".csv"), dtype=str,
                                     usecols=columns, chunksize=100_000):
                if name == "medications":
                    indicated = chunk[chunk.REASONCODE.isin(specialty)]
                    actual = indicated.ENCOUNTER.map(enc.specialty)
                    matched = actual.eq(expected(indicated.REASONCODE, indicated.ENCOUNTER))
                    for code, group in indicated.groupby("REASONCODE"):
                        counts[code]["indicated"] += len(group)
                        counts[code]["rx_lead"] += int(matched.loc[group.index].sum())
                events = chunk[chunk.ENCOUNTER.isin(selected.index)]
                if not events.PATIENT.eq(events.ENCOUNTER.map(selected.PATIENT)).all():
                    raise ValueError(f"Patient mismatch in {part}/{name}")
                if name == "observations":
                    events = events[events.CODE != "29299-5"]
                for code, n in events.ENCOUNTER.map(selected.REASONCODE).value_counts().items():
                    counts[code][name] += int(n)

    # A diagnosis without a care pathway is routed by the network's condition table
    # (config/care_routing/conditions.csv): the clinic that owns it, seen in primary care
    # first when the management class says so.
    routed = network["routing"]["conditions"]
    for code in sorted(set(counts) | set(specialty)):
        lead = specialty.get(code, "")
        clinic = config["specialty_clinics"].get(lead, "")
        if code not in pathway and code in routed:
            service = network["services"][routed[code]["service"]]
            pathway[code] = "Network routing"
            lead, clinic = service.get("specialty", ""), service["label"]
        if code in adult_lead:
            lead += " (<18) / " + adult_lead[code] + " (18+)"
            clinic += " (<18) / " + config["specialty_clinics"][adult_lead[code]] + " (18+)"
        record = counts[code]
        yield [code, labels.get(code, ""), pathway.get(code, "Outside configured routing"), lead,
               clinic,
               record["diagnosed"], record["ordered"], record["seen"], record["follow_up"],
               record["visits"], record["direct"], record["medications"],
               record["observations"], record["procedures"], record["dx_rows"],
               record["dx_lead"], record["indicated"], record["rx_lead"], record["reason_visits"]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohort", type=Path)
    parser.add_argument("--linked-events", type=Path, help="New CSV of events at single-team "
                        "visits with the configured lead. Observations have encounter evidence only.")
    args = parser.parse_args()
    if args.linked_events:
        with args.linked_events.open("x", newline="", encoding="utf8") as stream:
            events = csv.writer(stream)
            events.writerow(["PARTITION", "PATIENT", "TEAM", "CONDITION", "ENCOUNTER", "PROVIDER",
                             "SPECIALITY", "ORGANIZATION", "TABLE", "DATA_ROW", "CODE", "TIME",
                             "EVIDENCE"])
            result = list(summarize(args.cohort, events))
    else:
        result = list(summarize(args.cohort))
    writer = csv.writer(sys.stdout)
    writer.writerow(["SNOMED CT", "Observed description", "Pathway or service", "Lead specialty",
                     "Routing clinic", "People diagnosed", "People with orders", "People attending",
                     "Same-clinician orders", "Scheduled visits (all roles)", "Direct visits",
                     "Visit medication rows", "Observations excluding visit reason", "Procedure rows",
                     "Condition rows", "Condition rows with lead", "Medications with mapped indication",
                     "Indicated medications with lead", "Visits for the reason (any clinic)"])
    writer.writerows(result)
