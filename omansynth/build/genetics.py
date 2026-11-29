"""Generate the Oman genetics modules (consanguinity-aware genotype assignment
and the clinical pathways for haemoglobinopathies and G6PD deficiency).

Modules produced
  oman_genetics.json            parental consanguinity + HBB / HBA / G6PD genotypes at birth
  oman_sickle_cell.json         sickle-cell trait / disease (HbSS, HbS-beta-thal) pathways
  oman_beta_thalassemia.json    beta-thal trait / major pathways
  oman_alpha_thalassemia.json   alpha-thal trait / HbH disease pathways
  oman_g6pd_deficiency.json     G6PD deficiency screening / haemolysis pathway
"""
from __future__ import annotations

import math
from typing import Any

from .templates import DISCHARGE_HOME, ENC_FOLLOWUP, ENC_PROBLEM, RACE_BY_POP

Json = dict[str, Any]
CONS_LEVELS = ("first_cousin", "second_cousin_or_distant", "none")

ENC_NEWBORN = {"system": "SNOMED-CT", "code": "410620009", "display": "Well child visit (procedure)"}
ENC_ED = {"system": "SNOMED-CT", "code": "50849002", "display": "Emergency room admission (procedure)"}
ENC_PREMARITAL = {"system": "SNOMED-CT", "code": "185349003",
                  "display": "Encounter for check up (procedure)"}
CARE_PLAN = {"system": "SNOMED-CT", "code": "734163000", "display": "Care plan (record artifact)"}
HB = {"system": "LOINC", "code": "718-7", "display": "Hemoglobin [Mass/volume] in Blood"}
MCV = {"system": "LOINC", "code": "787-2", "display": "MCV [Entitic volume] by Automated count"}
FERRITIN = {"system": "LOINC", "code": "2276-4", "display": "Ferritin [Mass/volume] in Serum or Plasma"}
FOLIC = {"system": "RxNorm", "code": "310410", "display": "folic acid 1 MG Oral Tablet"}
PENV = {"system": "RxNorm", "code": "834061", "display": "Penicillin V Potassium 250 MG Oral Tablet"}
HYDROXYUREA = {"system": "RxNorm", "code": "197797", "display": "Hydroxyurea 500 MG Oral Capsule"}
IBUPROFEN = {"system": "RxNorm", "code": "206905", "display": "Ibuprofen 400 MG Oral Tablet [Ibu]"}
TRANSFUSION = {"system": "SNOMED-CT", "code": "116863004",
               "display": "Transfusion of red blood cells (procedure)"}


def _f(level: str, cons: Json) -> float:
    return {"first_cousin": cons["F_first_cousin"],
            "second_cousin_or_distant": cons["F_second_cousin_or_distant"],
            "none": 0.0}[level] + cons["F_background"]


def _genotypes(freqs: dict[str, float], F: float) -> dict[str, float]:
    """Multi-allele genotype frequencies with inbreeding F."""
    alleles = list(freqs)
    out = {}
    for i, a in enumerate(alleles):
        qa = freqs[a]
        out[a + a] = qa * qa + F * qa * (1 - qa)
        for b in alleles[i + 1:]:
            out[a + b] = 2 * qa * freqs[b] * (1 - F)
    s = sum(out.values())
    return {k: v / s for k, v in out.items()}


HBB_LABEL = {"AA": "AA", "AS": "AS", "AB": "AB", "SS": "SS", "SB": "SB", "BB": "BB"}
# alpha alleles: N = normal (aa), P = alpha+ (-a), Z = alpha0 (--)
HBA_LABEL = {"NN": "aa/aa", "NP": "-a/aa", "NZ": "--/aa", "PP": "-a/-a", "PZ": "--/-a",
             "ZZ": "--/--"}


def genetics_module(cfg: Json) -> Json:
    cons_all, af = cfg["consanguinity"], cfg["allele_frequencies"]
    states: Json = {"Terminal": {"type": "Terminal"}}
    branches = []
    for pop, race in RACE_BY_POP.items():
        cons = cons_all[pop]
        dist = []
        for level in CONS_LEVELS:
            s_cons = f"Consanguinity_{pop}_{level}"
            dist.append({"transition": s_cons, "distribution": round(cons[level], 6)})
            F = _f(level, cons)
            tag = f"{pop}_{level}"
            states[s_cons] = {"type": "SetAttribute", "attribute": "oman_parental_consanguinity",
                              "value": level, "direct_transition": f"HBB_Draw_{tag}"}
            # HBB locus: A, S, B
            q = af[pop]
            hbb = _genotypes({"A": 1 - q["HbS"] - q["beta_thal"], "S": q["HbS"],
                              "B": q["beta_thal"]}, F)
            states[f"HBB_Draw_{tag}"] = {"type": "Simple", "distributed_transition": [
                {"transition": f"HBB_{g}_{tag}", "distribution": round(p, 8)}
                for g, p in hbb.items()]}
            for g in hbb:
                states[f"HBB_{g}_{tag}"] = {"type": "SetAttribute", "attribute": "oman_hbb_genotype",
                                            "value": HBB_LABEL[g],
                                            "direct_transition": f"HBA_Draw_{tag}"}
            hba = _genotypes({"N": 1 - q["alpha_plus"] - q["alpha_zero"], "P": q["alpha_plus"],
                              "Z": q["alpha_zero"]}, F)
            hba.pop("ZZ", None)  # Hb Bart's hydrops fetalis: not compatible with live birth
            s = sum(hba.values())
            states[f"HBA_Draw_{tag}"] = {"type": "Simple", "distributed_transition": [
                {"transition": f"HBA_{g}_{tag}", "distribution": round(p / s, 8)}
                for g, p in hba.items()]}
            for g in hba:
                states[f"HBA_{g}_{tag}"] = {"type": "SetAttribute",
                                            "attribute": "oman_hba_genotype",
                                            "value": HBA_LABEL[g],
                                            "direct_transition": f"G6PD_Draw_{tag}"}
            qg = q["G6PD_def"]
            fem_aff = qg * qg + F * qg * (1 - qg)
            fem_het = 2 * qg * (1 - qg) * (1 - F)
            states[f"G6PD_Draw_{tag}"] = {"type": "Simple", "complex_transition": [
                {"condition": {"condition_type": "Gender", "gender": "M"},
                 "distributions": [{"transition": "G6PD_Deficient", "distribution": round(qg, 8)},
                                   {"transition": "G6PD_Normal", "distribution": round(1 - qg, 8)}]},
                {"distributions": [
                    {"transition": "G6PD_Deficient", "distribution": round(fem_aff, 8)},
                    {"transition": "G6PD_Heterozygous", "distribution": round(fem_het, 8)},
                    {"transition": "G6PD_Normal", "distribution": round(1 - fem_aff - fem_het, 8)}]}]}
        branches.append({"condition": {"condition_type": "Race", "race": race},
                         "distributions": dist})
    for status in ("Deficient", "Heterozygous", "Normal"):
        states[f"G6PD_{status}"] = {"type": "SetAttribute", "attribute": "oman_g6pd_status",
                                    "value": status.lower(), "direct_transition": "Terminal"}
    # fallback for any other race -> Omani parameters
    branches.append({"distributions": branches[0]["distributions"]})
    states["Initial"] = {"type": "Initial", "remarks": [
        "Assigns parental consanguinity (STEPS 2025) and HBB / HBA / G6PD genotypes at birth "
        "using allele frequencies corrected by Wright's inbreeding coefficient F."],
        "complex_transition": branches}
    return {"name": "Oman Genetics (consanguinity-adjusted genotypes)", "gmf_version": 2,
            "states": states}


# --------------------------------------------------------------------------- #
# Clinical pathway helpers
# --------------------------------------------------------------------------- #
def _cond(code: Json) -> list[Json]:
    out = [{"system": "SNOMED-CT", "code": code["code"], "display": code["display"]}]
    if code.get("icd10"):
        out.append({"system": "ICD-10-CM", "code": code["icd10"], "display": code["display"]})
    return out


def _wait_for_genotype(states: Json, first: str) -> None:
    states["Initial"] = {"type": "Initial", "direct_transition": "Wait_For_Genotype"}
    states["Wait_For_Genotype"] = {"type": "Delay", "exact": {"quantity": 1, "unit": "days"},
                                   "direct_transition": first}
    states["Terminal"] = {"type": "Terminal"}


def _trait_pathway(states: Json, tag: str, code: Json, attr: str, scr: Json,
                   mcv: tuple[float, float]) -> str:
    """Screening-driven detection of an asymptomatic carrier state."""
    entry = f"{tag}_Trait"
    states[entry] = {"type": "SetAttribute", "attribute": attr, "value": True,
                     "direct_transition": f"{tag}_Trait_Newborn_Check"}
    states[f"{tag}_Trait_Newborn_Check"] = {"type": "Simple", "complex_transition": [
        {"condition": {"condition_type": "Date", "operator": ">=",
                       "year": scr["newborn_program_start_year"]},
         "distributions": [{"transition": f"{tag}_Trait_Screen_Encounter",
                            "distribution": scr["newborn_detection_probability"]},
                           {"transition": f"{tag}_Trait_Wait_Marriage",
                            "distribution": round(1 - scr["newborn_detection_probability"], 6)}]},
        {"distributions": [{"transition": f"{tag}_Trait_Wait_Marriage", "distribution": 1.0}]}]}
    lo, hi = scr["premarital_age_range"]
    states[f"{tag}_Trait_Wait_Marriage"] = {"type": "Delay",
                                            "range": {"low": lo, "high": hi, "unit": "years"},
                                            "direct_transition": f"{tag}_Trait_Premarital_Check"}
    states[f"{tag}_Trait_Premarital_Check"] = {"type": "Simple", "complex_transition": [
        {"condition": {"condition_type": "Date", "operator": ">=",
                       "year": scr["premarital_program_start_year"]},
         "distributions": [{"transition": f"{tag}_Trait_Screen_Encounter",
                            "distribution": scr["premarital_uptake"]},
                           {"transition": f"{tag}_Trait_Wait_Incidental",
                            "distribution": round(1 - scr["premarital_uptake"], 6)}]},
        {"distributions": [{"transition": f"{tag}_Trait_Wait_Incidental", "distribution": 1.0}]}]}
    states[f"{tag}_Trait_Wait_Incidental"] = {"type": "Delay",
                                              "range": {"low": 1, "high": 25, "unit": "years"},
                                              "distributed_transition": [
                                                  {"transition": f"{tag}_Trait_Screen_Encounter",
                                                   "distribution": scr["incidental_lifetime_detection"]},
                                                  {"transition": "Terminal",
                                                   "distribution": round(
                                                       1 - scr["incidental_lifetime_detection"], 6)}]}
    states[f"{tag}_Trait_Screen_Encounter"] = {"type": "Encounter", "encounter_class": "ambulatory",
                                               "codes": [ENC_PREMARITAL], "reason": attr,
                                               "direct_transition": f"{tag}_Trait_MCV"}
    states[f"{tag}_Trait_MCV"] = {"type": "Observation", "category": "laboratory", "unit": "fL",
                                  "codes": [MCV], "range": {"low": mcv[0], "high": mcv[1]},
                                  "direct_transition": f"{tag}_Trait_Dx"}
    states[f"{tag}_Trait_Dx"] = {"type": "ConditionOnset", "codes": _cond(code),
                                 "assign_to_attribute": f"{attr}_condition",
                                 "direct_transition": f"{tag}_Trait_Set_Dx"}
    states[f"{tag}_Trait_Set_Dx"] = {"type": "SetAttribute", "attribute": f"{attr}_dx",
                                     "value": True, "direct_transition": f"{tag}_Trait_End"}
    states[f"{tag}_Trait_End"] = {"type": "EncounterEnd", "discharge_disposition": DISCHARGE_HOME,
                                  "direct_transition": "Terminal"}
    return entry


def _disease_dx(states: Json, tag: str, code: Json, attr: str, scr: Json, nxt: str) -> str:
    """Newborn screening (if available) else clinical diagnosis at 6-24 months."""
    entry = f"{tag}_Disease"
    states[entry] = {"type": "SetAttribute", "attribute": attr, "value": True,
                     "complex_transition": [
                         {"condition": {"condition_type": "Date", "operator": ">=",
                                        "year": scr["newborn_program_start_year"]},
                          "distributions": [
                              {"transition": f"{tag}_Dx_Encounter",
                               "distribution": scr["newborn_detection_probability"]},
                              {"transition": f"{tag}_Clinical_Delay",
                               "distribution": round(1 - scr["newborn_detection_probability"], 6)}]},
                         {"distributions": [{"transition": f"{tag}_Clinical_Delay",
                                             "distribution": 1.0}]}]}
    states[f"{tag}_Clinical_Delay"] = {"type": "Delay", "range": {"low": 6, "high": 24,
                                                                  "unit": "months"},
                                       "direct_transition": f"{tag}_Dx_Encounter"}
    states[f"{tag}_Dx_Encounter"] = {"type": "Encounter", "encounter_class": "ambulatory",
                                     "codes": [ENC_PROBLEM], "reason": attr,
                                     "direct_transition": f"{tag}_Dx_Condition"}
    states[f"{tag}_Dx_Condition"] = {"type": "ConditionOnset", "codes": _cond(code),
                                     "assign_to_attribute": f"{attr}_condition",
                                     "direct_transition": f"{tag}_Dx_Set"}
    states[f"{tag}_Dx_Set"] = {"type": "SetAttribute", "attribute": f"{attr}_dx", "value": True,
                               "direct_transition": nxt}
    return entry


def _care(states: Json, tag: str, attr: str, meds: list[Json], nxt: str) -> str:
    entry = f"{tag}_CarePlan"
    states[entry] = {"type": "CarePlanStart", "codes": [CARE_PLAN], "reason": f"{attr}_condition",
                     "direct_transition": f"{tag}_Med_0" if meds else nxt}
    for i, m in enumerate(meds):
        states[f"{tag}_Med_{i}"] = {"type": "MedicationOrder", "codes": [m],
                                    "reason": f"{attr}_condition", "chronic": True,
                                    "direct_transition": f"{tag}_Med_{i + 1}"
                                    if i + 1 < len(meds) else nxt}
    return entry


def sickle_cell_module(cfg: Json) -> Json:
    scr, codes = cfg["screening"], cfg["codes"]
    st: Json = {}
    _wait_for_genotype(st, "Route")
    st["Route"] = {"type": "Simple", "conditional_transition": [
        {"condition": {"condition_type": "Attribute", "attribute": "oman_hbb_genotype",
                       "operator": "==", "value": "SS"}, "transition": "SCD_Disease"},
        {"condition": {"condition_type": "Attribute", "attribute": "oman_hbb_genotype",
                       "operator": "==", "value": "SB"}, "transition": "SBT_Disease"},
        {"condition": {"condition_type": "Attribute", "attribute": "oman_hbb_genotype",
                       "operator": "==", "value": "AS"}, "transition": "SCT_Trait"},
        {"transition": "Terminal"}]}
    _trait_pathway(st, "SCT", codes["sickle_cell_trait"], "oman_sickle_cell_trait", scr,
                   (78, 92))
    for tag, code in (("SCD", codes["sickle_cell_disease"]), ("SBT", codes["sickle_beta_thal"])):
        end = f"{tag}_End_Dx"
        _disease_dx(st, tag, code, "oman_sickle_cell_disease", scr, f"{tag}_Dx_Hb")
        st[f"{tag}_Dx_Hb"] = {"type": "Observation", "category": "laboratory", "unit": "g/dL",
                              "codes": [HB], "range": {"low": 6.0, "high": 9.5},
                              "direct_transition": f"{tag}_CarePlan"}
        _care(st, tag, "oman_sickle_cell_disease", [FOLIC, PENV], end)
        st[end] = {"type": "EncounterEnd", "discharge_disposition": DISCHARGE_HOME,
                   "direct_transition": f"{tag}_Followup_Delay"}
        st[f"{tag}_Followup_Delay"] = {"type": "Delay", "range": {"low": 3, "high": 6,
                                                                  "unit": "months"},
                                       "distributed_transition": [
                                           {"transition": f"{tag}_Crisis", "distribution": 0.25},
                                           {"transition": f"{tag}_Followup", "distribution": 0.75}]}
        st[f"{tag}_Followup"] = {"type": "Encounter", "encounter_class": "ambulatory",
                                 "codes": [ENC_FOLLOWUP], "reason": "oman_sickle_cell_disease_condition",
                                 "direct_transition": f"{tag}_Followup_Hb"}
        st[f"{tag}_Followup_Hb"] = {"type": "Observation", "category": "laboratory",
                                    "unit": "g/dL", "codes": [HB],
                                    "range": {"low": 6.0, "high": 9.5},
                                    "complex_transition": [
                                        {"condition": {"condition_type": "And", "conditions": [
                                            {"condition_type": "Age", "operator": ">=",
                                             "quantity": 2, "unit": "years"},
                                            {"condition_type": "Attribute",
                                             "attribute": "oman_scd_hydroxyurea",
                                             "operator": "is nil"}]},
                                         "distributions": [
                                             {"transition": f"{tag}_Start_HU", "distribution": 0.15},
                                             {"transition": f"{tag}_End_Followup",
                                              "distribution": 0.85}]},
                                        {"distributions": [{"transition": f"{tag}_End_Followup",
                                                            "distribution": 1.0}]}]}
        st[f"{tag}_Start_HU"] = {"type": "MedicationOrder", "codes": [HYDROXYUREA],
                                 "reason": "oman_sickle_cell_disease_condition", "chronic": True,
                                 "assign_to_attribute": "oman_scd_hydroxyurea",
                                 "direct_transition": f"{tag}_End_Followup"}
        st[f"{tag}_End_Followup"] = {"type": "EncounterEnd", "discharge_disposition": DISCHARGE_HOME,
                                     "direct_transition": f"{tag}_Followup_Delay"}
        st[f"{tag}_Crisis"] = {"type": "Encounter", "encounter_class": "emergency",
                               "codes": [ENC_ED], "reason": "oman_sickle_cell_disease_condition",
                               "direct_transition": f"{tag}_Crisis_Hb"}
        st[f"{tag}_Crisis_Hb"] = {"type": "Observation", "category": "laboratory", "unit": "g/dL",
                                  "codes": [HB], "range": {"low": 5.0, "high": 8.0},
                                  "direct_transition": f"{tag}_Crisis_Analgesia"}
        st[f"{tag}_Crisis_Analgesia"] = {"type": "MedicationOrder", "codes": [IBUPROFEN],
                                         "reason": "oman_sickle_cell_disease_condition",
                                         "direct_transition": f"{tag}_Crisis_Transfusion_Check"}
        st[f"{tag}_Crisis_Transfusion_Check"] = {"type": "Simple", "distributed_transition": [
            {"transition": f"{tag}_Crisis_Transfusion", "distribution": 0.3},
            {"transition": f"{tag}_Crisis_End", "distribution": 0.7}]}
        st[f"{tag}_Crisis_Transfusion"] = {"type": "Procedure", "codes": [TRANSFUSION],
                                           "reason": "oman_sickle_cell_disease_condition",
                                           "duration": {"low": 2, "high": 4, "unit": "hours"},
                                           "direct_transition": f"{tag}_Crisis_End"}
        st[f"{tag}_Crisis_End"] = {"type": "EncounterEnd", "discharge_disposition": DISCHARGE_HOME,
                                   "direct_transition": f"{tag}_Followup_Delay"}
    return {"name": "Oman Sickle Cell Disorders", "gmf_version": 2, "states": st}


def beta_thal_module(cfg: Json) -> Json:
    scr, codes = cfg["screening"], cfg["codes"]
    st: Json = {}
    _wait_for_genotype(st, "Route")
    st["Route"] = {"type": "Simple", "conditional_transition": [
        {"condition": {"condition_type": "Attribute", "attribute": "oman_hbb_genotype",
                       "operator": "==", "value": "BB"}, "transition": "BTM_Disease"},
        {"condition": {"condition_type": "Attribute", "attribute": "oman_hbb_genotype",
                       "operator": "==", "value": "AB"}, "transition": "BTT_Trait"},
        {"transition": "Terminal"}]}
    _trait_pathway(st, "BTT", codes["beta_thal_trait"], "oman_beta_thal_trait", scr, (60, 72))
    _disease_dx(st, "BTM", codes["beta_thal_major"], "oman_beta_thal_major", scr, "BTM_Dx_Hb")
    st["BTM_Dx_Hb"] = {"type": "Observation", "category": "laboratory", "unit": "g/dL",
                       "codes": [HB], "range": {"low": 4.0, "high": 7.0},
                       "direct_transition": "BTM_CarePlan"}
    _care(st, "BTM", "oman_beta_thal_major", [FOLIC], "BTM_End_Dx")
    st["BTM_End_Dx"] = {"type": "EncounterEnd", "discharge_disposition": DISCHARGE_HOME,
                        "direct_transition": "BTM_Transfusion_Delay"}
    st["BTM_Transfusion_Delay"] = {"type": "Delay", "range": {"low": 3, "high": 5,
                                                             "unit": "weeks"},
                                   "direct_transition": "BTM_Transfusion_Encounter"}
    st["BTM_Transfusion_Encounter"] = {"type": "Encounter", "encounter_class": "outpatient",
                                       "codes": [ENC_FOLLOWUP],
                                       "reason": "oman_beta_thal_major_condition",
                                       "direct_transition": "BTM_PreTx_Hb"}
    st["BTM_PreTx_Hb"] = {"type": "Observation", "category": "laboratory", "unit": "g/dL",
                          "codes": [HB], "range": {"low": 8.5, "high": 10.0},
                          "direct_transition": "BTM_Transfusion"}
    st["BTM_Transfusion"] = {"type": "Procedure", "codes": [TRANSFUSION],
                             "reason": "oman_beta_thal_major_condition",
                             "duration": {"low": 2, "high": 4, "unit": "hours"},
                             "distributed_transition": [
                                 {"transition": "BTM_Ferritin", "distribution": 0.25},
                                 {"transition": "BTM_Transfusion_End", "distribution": 0.75}]}
    st["BTM_Ferritin"] = {"type": "Observation", "category": "laboratory", "unit": "ng/mL",
                          "codes": [FERRITIN], "range": {"low": 1000, "high": 4000},
                          "direct_transition": "BTM_Transfusion_End"}
    st["BTM_Transfusion_End"] = {"type": "EncounterEnd", "discharge_disposition": DISCHARGE_HOME,
                                 "direct_transition": "BTM_Transfusion_Delay"}
    return {"name": "Oman Beta Thalassaemia", "gmf_version": 2, "states": st}


def alpha_thal_module(cfg: Json) -> Json:
    scr, codes = cfg["screening"], cfg["codes"]
    st: Json = {}
    _wait_for_genotype(st, "Route")
    st["Route"] = {"type": "Simple", "conditional_transition": [
        {"condition": {"condition_type": "Attribute", "attribute": "oman_hba_genotype",
                       "operator": "==", "value": "--/-a"}, "transition": "HBH_Disease"},
        {"condition": {"condition_type": "Or", "conditions": [
            {"condition_type": "Attribute", "attribute": "oman_hba_genotype", "operator": "==",
             "value": "-a/-a"},
            {"condition_type": "Attribute", "attribute": "oman_hba_genotype", "operator": "==",
             "value": "--/aa"}]}, "transition": "ATT_Trait"},
        {"transition": "Terminal"}]}
    # alpha-thal trait is usually found only on work-up of microcytosis; no newborn
    # programme detection (Hb Bart's not routinely reported) -> premarital/incidental
    a_scr = dict(scr, newborn_detection_probability=0.0, premarital_uptake=scr["premarital_uptake"] * 0.4,
                 incidental_lifetime_detection=0.15)
    _trait_pathway(st, "ATT", codes["alpha_thal"], "oman_alpha_thal_trait", a_scr, (66, 78))
    _disease_dx(st, "HBH", codes["alpha_thal"], "oman_hbh_disease", scr, "HBH_Dx_Hb")
    st["HBH_Dx_Hb"] = {"type": "Observation", "category": "laboratory", "unit": "g/dL",
                       "codes": [HB], "range": {"low": 7.0, "high": 10.0},
                       "direct_transition": "HBH_CarePlan"}
    _care(st, "HBH", "oman_hbh_disease", [FOLIC], "HBH_End")
    st["HBH_End"] = {"type": "EncounterEnd", "discharge_disposition": DISCHARGE_HOME,
                     "direct_transition": "Terminal"}
    return {"name": "Oman Alpha Thalassaemia", "gmf_version": 2, "states": st}


def g6pd_module(cfg: Json) -> Json:
    scr, codes = cfg["screening"], cfg["codes"]
    code = codes["g6pd_deficiency"]
    st: Json = {}
    _wait_for_genotype(st, "Route")
    st["Route"] = {"type": "Simple", "conditional_transition": [
        {"condition": {"condition_type": "Attribute", "attribute": "oman_g6pd_status",
                       "operator": "==", "value": "deficient"}, "transition": "G6PD_True"},
        {"transition": "Terminal"}]}
    p_nb = scr["newborn_detection_probability"]
    p_cl = scr["g6pd_clinical_detection_unscreened"]
    st["G6PD_True"] = {"type": "SetAttribute", "attribute": "oman_g6pd_deficiency", "value": True,
                       "complex_transition": [
                           {"condition": {"condition_type": "Date", "operator": ">=",
                                          "year": scr["newborn_program_start_year"]},
                            "distributions": [{"transition": "G6PD_Dx_Encounter",
                                               "distribution": p_nb},
                                              {"transition": "G6PD_Clinical_Delay",
                                               "distribution": round(1 - p_nb, 6)}]},
                           {"distributions": [{"transition": "G6PD_Clinical_Delay",
                                               "distribution": 1.0}]}]}
    st["G6PD_Clinical_Delay"] = {"type": "Delay", "range": {"low": 1, "high": 40, "unit": "years"},
                                 "distributed_transition": [
                                     {"transition": "G6PD_Haemolysis_Encounter",
                                      "distribution": p_cl},
                                     {"transition": "Terminal", "distribution": round(1 - p_cl, 6)}]}
    st["G6PD_Haemolysis_Encounter"] = {"type": "Encounter", "encounter_class": "emergency",
                                       "codes": [ENC_ED], "reason": "oman_g6pd_deficiency",
                                       "direct_transition": "G6PD_Haemolysis_Hb"}
    st["G6PD_Haemolysis_Hb"] = {"type": "Observation", "category": "laboratory", "unit": "g/dL",
                                "codes": [HB], "range": {"low": 6.0, "high": 10.0},
                                "direct_transition": "G6PD_Condition"}
    st["G6PD_Dx_Encounter"] = {"type": "Encounter", "encounter_class": "ambulatory",
                               "codes": [ENC_NEWBORN], "reason": "oman_g6pd_deficiency",
                               "direct_transition": "G6PD_Condition"}
    st["G6PD_Condition"] = {"type": "ConditionOnset", "codes": _cond(code),
                            "assign_to_attribute": "oman_g6pd_deficiency_condition",
                            "direct_transition": "G6PD_Set_Dx"}
    st["G6PD_Set_Dx"] = {"type": "SetAttribute", "attribute": "oman_g6pd_deficiency_dx",
                         "value": True, "direct_transition": "G6PD_End"}
    st["G6PD_End"] = {"type": "EncounterEnd", "discharge_disposition": DISCHARGE_HOME,
                      "direct_transition": "Terminal"}
    return {"name": "Oman G6PD Deficiency", "gmf_version": 2, "states": st}


def build_genetics_modules(cfg: Json) -> dict[str, Json]:
    return {"oman_genetics": genetics_module(cfg),
            "oman_sickle_cell": sickle_cell_module(cfg),
            "oman_beta_thalassemia": beta_thal_module(cfg),
            "oman_alpha_thalassemia": alpha_thal_module(cfg),
            "oman_g6pd_deficiency": g6pd_module(cfg)}


def expected_prevalence(cfg: Json, pop: str = "omani") -> dict[str, float]:
    """Analytic expectation (used in docs / validation)."""
    cons, q = cfg["consanguinity"][pop], cfg["allele_frequencies"][pop]
    out = {k: 0.0 for k in ("SS", "SB", "AS", "AB", "BB", "alpha_trait", "HbH", "g6pd_m", "g6pd_f")}
    for level in CONS_LEVELS:
        w, F = cons[level], _f(level, cons)
        hbb = _genotypes({"A": 1 - q["HbS"] - q["beta_thal"], "S": q["HbS"], "B": q["beta_thal"]}, F)
        hba = _genotypes({"N": 1 - q["alpha_plus"] - q["alpha_zero"], "P": q["alpha_plus"],
                          "Z": q["alpha_zero"]}, F)
        for g in ("SS", "SB", "AS", "AB", "BB"):
            out[g] += w * hbb[g]
        out["alpha_trait"] += w * (hba["PP"] + hba["NZ"])
        out["HbH"] += w * hba["PZ"]
        qg = q["G6PD_def"]
        out["g6pd_m"] += w * qg
        out["g6pd_f"] += w * (qg * qg + F * qg * (1 - qg))
    return out
