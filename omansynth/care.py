"""Export relationships recorded by the Java module. Never create or reschedule visits here."""
from __future__ import annotations

import csv
import json
from collections import Counter
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

TABLES = {
    "care_teams": "Id PATIENT PATHWAY CODE DIAGNOSIS_ENCOUNTER START STOP",
    "care_team_members": "TEAM PATIENT ROLE PROVIDER START STOP",
    "referrals": "Id TEAM PATIENT ORDERED REFERRER PROVIDER ROLE ORGANIZATION REASONCODE "
                 "SERVICE FIRST_VISIT STATUS MISSED_COUNT",
    "specialist_visits": "ENCOUNTER PATIENT START TEAM REFERRAL PROVIDER NAME ROLE SPECIALITY "
                         "ORGANIZATION FACILITY REASONCODE SERVICE",
    "missed_visits": "PATIENT REFERRAL DATE ROLE REASONCODE",
}


def stamp(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat(timespec="seconds") if ms else ""


def fhir_links(file: Path, patient: str, rows: list[dict]) -> None:
    """Add team and order resources to an existing native R4 transaction bundle."""
    bundle = json.loads(file.read_text(encoding="utf8"))
    encounters = {e["resource"]["id"]: e["resource"] for e in bundle["entry"]
                  if e["resource"]["resourceType"] == "Encounter"}
    subject = {"reference": "urn:uuid:" + patient}
    teams = {}

    def append(resource):
        kind = resource["resourceType"]
        bundle["entry"].append({"resource": resource, "fullUrl": "urn:uuid:" + resource["id"],
                                "request": {"method": "POST", "url": kind}})

    for r in rows:
        period = {"start": stamp(r["ordered"])}
        if r["closed"]:
            period["end"] = stamp(r["closed"])
        reason = [{"coding": [{"system": "http://snomed.info/sct", "code": r["code"]}]}]
        if not r.get("system", "SNOMED-CT").upper().startswith("SNOMED"):
            reason = [{"text": r["pathway"]}]
        origin = encounters.get(r["origin"])
        requester = (origin["participant"][0]["individual"]
                     if origin and origin.get("participant") else None)
        if r["team"] not in teams:
            participants = [{"member": subject, "role": [{"text": "Patient"}]}]
            if requester:
                participants.append({"member": requester, "role": [{"text": "Diagnosing clinician"}]})
            team = dict(resourceType="CareTeam", id=r["team"], name=r["pathway"],
                        status="inactive" if r["closed"] else "active", period=period,
                        reasonCode=reason, subject=subject, participant=participants)
            if origin:
                team["encounter"] = {"reference": "urn:uuid:" + r["origin"]}
            teams[r["team"]] = team
            append(team)
        if "referral" not in r:
            continue
        seen = r["encounters"]
        order = dict(resourceType="ServiceRequest", id=r["referral"], intent="order",
                     status="completed" if seen else ("revoked" if r["closed"] else "active"),
                     subject=subject, authoredOn=period["start"], reasonCode=reason,
                     code={"text": r["visit"]["service"]})
        if requester:
            order["requester"] = requester
        if seen:
            member = encounters[seen[0]]["participant"][0]["individual"]
            order["performer"] = [member]
            teams[r["team"]]["participant"].append({
                "member": member, "role": [{"text": r["visit"]["role"]}],
                "period": dict(period, start=stamp(r["times"][seen[0]]))})
        for key in seen:
            enc = encounters[key]
            enc.setdefault("basedOn", []).append({"reference": "urn:uuid:" + r["referral"]})
            enc["serviceType"] = order["code"]
        append(order)
    tmp = file.with_suffix(".tmp")
    tmp.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf8")
    tmp.replace(file)


def export_care(out: Path, formats: list[str]) -> dict:
    """Read one accepted patient at a time. IDs come from the live Synthea record."""
    want_csv = bool({"csv", "all"}.intersection(formats))
    want_fhir = bool({"fhir", "all"}.intersection(formats))
    stats = Counter()
    roles = Counter()
    with ExitStack() as stack:
        writers = {}
        if want_csv:
            for name, fields in TABLES.items():
                f = stack.enter_context((out / "csv" / (name + ".csv")).open(
                    "w", newline="", encoding="utf8"))
                writers[name] = csv.writer(f)
                writers[name].writerow(fields.split())

        def emit(table, *row):
            stats[table] += 1
            if want_csv:
                writers[table].writerow(row)

        trace = stack.enter_context((out / "care_events.ndjson").open(encoding="utf8"))
        for line in trace:
            obj = json.loads(line)
            pid, rows = obj["patient"], obj["referrals"] + obj.get("diagnoses", [])
            stats["patients"] += 1
            if want_fhir and rows:
                fhir_links(out / "fhir" / (pid + ".json"), pid, rows)
            teams = set()
            for r in rows:
                team, rid, code = r["team"], r.get("referral"), r["code"]
                start, stop = stamp(r["ordered"]), stamp(r["closed"])
                if team not in teams:
                    teams.add(team)
                    emit("care_teams", team, pid, r["pathway"], code, r["origin"], start, stop)
                    if r["referrer"]:
                        emit("care_team_members", team, pid, "Diagnosing clinician",
                             r["referrer"], start, stop)
                if rid is None:
                    stats["diagnosis_only_teams"] += 1
                    continue
                visit, seen = r["visit"], r["encounters"]
                if seen:
                    emit("care_team_members", team, pid, visit["role"], r["provider"],
                         stamp(r["times"][seen[0]]), stop)
                emit("referrals", rid, team, pid, start, r["referrer"], r["provider"],
                     visit["role"], r["organization"], code, visit["service"],
                     seen[0] if seen else "", "seen" if seen else ("closed" if stop else "pending"),
                     len(r["missed"]))
                for missed in r["missed"]:
                    emit("missed_visits", pid, rid, stamp(missed), visit["role"], code)
                for eid in seen:
                    roles[visit["role"]] += 1
                    emit("specialist_visits", eid, pid, stamp(r["times"][eid]), team, rid,
                         r["provider"], r["providerName"], visit["role"], visit["specialty"],
                         r["organization"], r["facility"], code, visit["service"])
    return {**stats, "visits_by_role": dict(roles)}


def check_exports(out: Path, cfg) -> int:
    """Fail if Synthea silently dropped patients or an expected output."""
    from .build.properties import ALL_CSV
    formats = set(cfg.formats)
    if "all" in formats:
        formats.update(["csv", "fhir", "ccda", "text", "json", "notes"])
    if "csv" in formats:
        root = out / "csv"
        missing = [name for name in ALL_CSV if not (root / (name + ".csv")).is_file()]
        if missing:
            raise RuntimeError(f"Missing CSV exports: {missing}")
        with (root / "patients.csv").open(newline="", encoding="utf8") as f:
            pts = list(csv.DictReader(f))
        living = sum(not p["DEATHDATE"] for p in pts)
        if living != cfg.population or len({p["Id"] for p in pts}) != len(pts):
            raise RuntimeError(f"Expected {cfg.population} living patients, got {living}. Check synthea_run.log.")
        count = len(pts)
    else:
        meta = next((out / "metadata").glob("*.json"))
        count = json.loads(meta.read_text())["patientCount"]
    for key, ext in (("json","json"), ("ccda","xml"), ("text","txt"), ("notes","txt"), ("fhir","json")):
        if key in formats:
            actual = sum(1 for f in (out / key).glob("*." + ext) if "Information" not in f.name)
            if actual != count:
                raise RuntimeError(f"Expected {count} {key} patient documents, got {actual}")
    return count
