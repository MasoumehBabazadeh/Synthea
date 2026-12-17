"""Plausibility checks on a finished run (docs/UTILISATION.md, "Result").

Run from the repository root:  python scripts/plausibility_checks.py RUN_DIR [YEAR]
RUN_DIR is the output directory of a run or of a batch; the run must keep all CSV tables.
"""
import sys, glob, yaml
import pandas as pd
pd.set_option("display.width", 220)
run, year = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "2025")
dirs = sorted(glob.glob(f"{run}/**/csv", recursive=True))
def rd(name, **kw):
    return pd.concat([pd.read_csv(f"{d}/{name}.csv", dtype=str, keep_default_na=False, **kw) for d in dirs], ignore_index=True)
spec = yaml.safe_load(open("config/epidemiology/outpatient_morbidity.yaml"))
lim, chronic, longer = {}, set(), set()
for r in spec["rows"]:
    for c in r["concepts"]:
        lim.setdefault(c["code"], []).append(c.get("ages", [0, 200]))
        if c.get("chronic"): chronic.add(c["code"])
        if "days" in c: longer.add(c["code"])
pat = rd("patients", usecols=["Id", "BIRTHDATE", "GENDER"]).set_index("Id")
born = pd.to_datetime(pat.BIRTHDATE)
n = len(pat); print("patients", n, "in", len(dirs), "parts")
cond = rd("conditions")
cond["age"] = (pd.to_datetime(cond.START.str[:10]) - cond.PATIENT.map(born)).dt.days / 365.25
cond["sex"] = cond.PATIENT.map(pat.GENDER)
m = cond[cond.CODE.isin(lim)]
bad = m[~m.apply(lambda r: any(a - 0.1 <= r.age < b + 0.1 for a, b in lim[r.CODE]), axis=1)]
print(f"1. module diagnoses {len(m)}; outside their age range: {len(bad)} ({len(bad)/len(m):.4%})")
print(bad.groupby("DESCRIPTION").age.agg(["size", "min", "max"]).round(1).head(8).to_string())
female = {"266599000", "80182007", "386692008", "14302001", "198130006", "76742009", "271939006"}
print("   female-only diagnoses in males:", int(((m.sex == "M") & m.CODE.isin(female)).sum()))
mens = cond[cond.CODE.isin({"266599000", "80182007", "386692008", "14302001"})]
print(f"   menstrual diagnoses: age {mens.age.min():.1f}-{mens.age.max():.1f}")
days = (pd.to_datetime(m.STOP.str[:10], errors="coerce") - pd.to_datetime(m.START.str[:10])).dt.days
print(f"   chronic ones closed: {int(m[m.CODE.isin(chronic)].STOP.ne('').sum())} of {int(m.CODE.isin(chronic).sum())};"
      f" acute median days {days[~m.CODE.isin(chronic | longer)].median():.0f};"
      f" longer ones median days {days[m.CODE.isin(longer)].median():.0f}")
enc = rd("encounters", usecols=["Id", "START", "PATIENT", "ENCOUNTERCLASS", "CODE", "DESCRIPTION", "REASONCODE", "REASONDESCRIPTION"])
svc = rd("encounter_services", usecols=["ENCOUNTER", "SERVICE", "CARE_LEVEL", "ROUTING_RULE"])
enc = enc.merge(svc, left_on="Id", right_on="ENCOUNTER", how="left")
enc["age"] = (pd.to_datetime(enc.START.str[:10]) - enc.PATIENT.map(born)).dt.days / 365.25
y = enc[enc.START.str[:4] == year]
first = y[y.CODE.isin({"185345009", "50849002"}) & y.REASONCODE.isin(lim)]
print(f"2. first visits of module episodes in {year}: {len(first)}; by clinic:",
      (first.SERVICE.value_counts(normalize=True).round(4).head(4)).to_dict())
spec_v = y[(y.CARE_LEVEL == "specialist") & (y.ENCOUNTERCLASS != "inpatient")]
rule = spec_v.ROUTING_RULE.str.split("+").str[0]
print("   specialist clinic visits by rule:", rule.value_counts(normalize=True).round(3).to_dict())
tab = pd.crosstab(spec_v.SERVICE, rule); tab["all"] = tab.sum(axis=1)
print(tab.sort_values("all", ascending=False).head(14).to_string())
ref = y[y.ROUTING_RULE.fillna("").str.startswith("referral")]
per = ref.groupby(["PATIENT", "REASONCODE"]).size()
print(f"   referral visits {len(ref)}; visits per referral in the year: mean {per.mean():.2f}, max {per.max()}")
top = ref.groupby("SERVICE").REASONDESCRIPTION.agg(lambda s: s.value_counts(normalize=True).round(2).head(3).to_dict())
print(top.to_string())
rf = rd("referrals")
print("   referral records:", len(rf), "| status:", rf.STATUS.value_counts().head(4).to_dict() if "STATUS" in rf else "")
proc = rd("procedures", usecols=["START", "PATIENT", "CODE", "DESCRIPTION"])
dia = proc[proc.CODE.isin({"265764009", "302497006"}) & (proc.START.str[:4] == year)]
if len(dia):
    s = dia.groupby("PATIENT").size()
    print(f"3. dialysis in {year}: {len(s)} patients ({len(s)/n*1e5:.0f} per 100,000; report 89.5), "
          f"sessions per patient per month {s.mean()/12:.1f} (report 11.8); per patient: {sorted(s.tolist())}")
else:
    print("3. no dialysis sessions")
deliv = enc[(enc.START.str[:4].astype(int) >= int(year) - 4) & (enc.START.str[:4] <= year)
            & enc.DESCRIPTION.str.contains("Obstetric emergency hospital admission|childbirth|delivery", case=False, regex=True)]
birth = pat[(pat.BIRTHDATE.str[:4].astype(int) >= int(year) - 4)]
print(f"4. deliveries in five years: {len(deliv)} encounters; newborns in cohort {len(birth)}")
if len(deliv):
    a = deliv.age
    print(f"   age of mother: mean {a.mean():.1f}; under 20: {(a<20).mean():.3f}; 20-29: {((a>=20)&(a<30)).mean():.3f};"
          f" 30-39: {((a>=30)&(a<40)).mean():.3f}; 40 and over: {(a>=40).mean():.3f}")
uc = y[y.DESCRIPTION.str.contains("Urgent care", case=False)]
print(f"5. urgent care visits per person {len(uc)/n:.3f}; most for one patient {uc.groupby('PATIENT').size().max() if len(uc) else 0}")
med = rd("medications", usecols=["START", "STOP", "PATIENT", "DESCRIPTION", "REASONCODE"])
w = pat[(pat.GENDER == "F")]
age_end = (pd.Timestamp(f"{year}-12-31") - pd.to_datetime(w.BIRTHDATE)).dt.days / 365.25
w = w[(age_end >= 15) & (age_end < 50)]
names = "Mirena|Kyleena|Liletta|NuvaRing|Implanon|Nexplanon|Depo|medroxyPROGESTERone|Yaz|Levora|Natazia|Camila|Jolivette|Errin|Seasonique|Trinessa|estradiol|norethindrone|Levonorgestrel|Etonogestrel|drospirenone|Ortho"
cm = med[med.PATIENT.isin(w.index) & med.DESCRIPTION.str.contains(names, case=False, regex=True)]
active = cm[(cm.STOP == "") | (cm.STOP.str[:10] > f"{year}-12-31")]
active = active[active.START.str[:10] <= f"{year}-12-31"]
print(f"6. women 15-49: {len(w)}; with an open hormonal contraceptive prescription: {active.PATIENT.nunique()/len(w):.3f}")
print("   ", active.DESCRIPTION.str[:40].value_counts().head(6).to_dict())
