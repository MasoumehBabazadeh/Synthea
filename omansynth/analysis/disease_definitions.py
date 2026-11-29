"""Case definitions used by the epidemiological dashboard.

A case definition says *how a disease is recognised in the generated records*
(which SNOMED CT codes in conditions.csv, or which description keywords).  It
contains no prevalence values: every number in the dashboard is computed from
the CSV output.
"""
from __future__ import annotations

# group -> list of (key, label, definition)
# definition: {"codes": [...]} and/or {"keywords": [...], "exclude": [...]}, optional "sex"
DISEASES: dict[str, list[tuple[str, str, dict]]] = {
    "Cardiometabolic": [
        ("hypertension", "Hypertension", {"codes": ["59621000"]}),
        ("t2dm", "Type 2 diabetes", {"codes": ["44054006"]}),
        ("t1dm", "Type 1 diabetes", {"codes": ["46635009"]}),
        ("prediabetes", "Prediabetes", {"codes": ["714628002"]}),
        ("dyslipidaemia", "Hyperlipidaemia / dyslipidaemia",
         {"codes": ["55822004", "13644009"]}),
        ("hypertriglyceridaemia", "Hypertriglyceridaemia", {"codes": ["302870006"]}),
        ("metabolic_syndrome", "Metabolic syndrome", {"codes": ["237602007"]}),
        ("obesity_dx", "Obesity (BMI 30+ finding recorded)",
         {"codes": ["162864005", "408512008"]}),
        ("ihd", "Ischaemic heart disease (incl. MI)",
         {"codes": ["414545008", "53741008", "22298006", "399211009", "401303003",
                    "401314000"]}),
        ("mi", "Myocardial infarction (ever)",
         {"codes": ["22298006", "399211009", "401303003", "401314000"]}),
        ("stroke", "Stroke", {"codes": ["230690007"]}),
        ("heart_failure", "Heart failure", {"codes": ["88805009", "84114007"]}),
        ("af", "Atrial fibrillation", {"codes": ["49436004"]}),
        ("ckd", "Chronic kidney disease (any stage)",
         {"codes": ["431855005", "431856006", "433144002", "431857002", "46177005",
                    "709044004"]}),
        ("ckd3", "Chronic kidney disease stage 3-5",
         {"codes": ["433144002", "431857002", "46177005"]}),
    ],
    "Liver": [
        ("masld", "Fatty liver (steatosis / MASLD)", {"codes": ["197321007"]}),
        ("hbv", "Chronic hepatitis B", {"codes": ["61977001"]}),
        ("hcv", "Chronic hepatitis C", {"codes": ["128302006"]}),
        ("cirrhosis", "Cirrhosis of liver", {"codes": ["19943007"]}),
    ],
    "Blood": [
        ("ida", "Iron-deficiency anaemia", {"codes": ["87522002"]}),
        ("anaemia_any", "Anaemia (any type)",
         {"keywords": ["anemia", "anaemia"], "exclude": ["sickle"]}),
        ("sct", "Sickle-cell trait", {"codes": ["16402000"]}),
        ("scd", "Sickle-cell disease (HbSS / HbS-beta-thal)",
         {"codes": ["127040003", "417357006"]}),
        ("btt", "Beta-thalassaemia trait (minor)", {"codes": ["86715000"]}),
        ("btm", "Beta-thalassaemia major", {"codes": ["65959000"]}),
        ("alpha_thal", "Alpha-thalassaemia", {"codes": ["68913001"]}),
        ("g6pd", "G6PD deficiency", {"codes": ["62403005"]}),
    ],
    "Immune, allergy & respiratory": [
        ("asthma", "Asthma", {"codes": ["195967001", "233678006"]}),
        ("copd", "COPD (emphysema / chronic bronchitis)",
         {"codes": ["185086009", "87433001"]}),
        ("allergic_rhinitis", "Allergic rhinitis",
         {"codes": ["367498001", "446096008", "232353008"]}),
        ("atopic_dermatitis", "Atopic dermatitis", {"codes": ["24079001"]}),
        ("ra", "Rheumatoid arthritis", {"codes": ["69896004"]}),
        ("sle", "Systemic lupus erythematosus", {"codes": ["200936003"]}),
        ("ms", "Multiple sclerosis", {"codes": ["24700007"]}),
        ("psoriasis", "Psoriasis", {"codes": ["9014002"]}),
        ("ibd", "Inflammatory bowel disease", {"codes": ["34000006", "64766004"]}),
        ("coeliac", "Coeliac disease", {"codes": ["396331005"]}),
        ("hypothyroid", "Hypothyroidism", {"codes": ["83664006"]}),
    ],
    "Mental & neurological": [
        ("depression", "Depression (MDD / major depression)",
         {"codes": ["370143000", "36923009"]}),
        ("anxiety", "Generalised anxiety disorder", {"codes": ["21897009"]}),
        ("bipolar", "Bipolar disorder", {"codes": ["13746004"]}),
        ("epilepsy", "Epilepsy / seizure disorder", {"codes": ["84757009", "128613002"]}),
        ("dementia", "Dementia (Alzheimer's)", {"codes": ["26929004", "230265002"]}),
        ("migraine", "Migraine", {"codes": ["37796009", "124171000119105"]}),
        ("parkinson", "Parkinson's disease", {"codes": ["49049000"]}),
    ],
    "Cancer": [
        ("cancer_any", "Any malignant neoplasm",
         {"keywords": ["malignant", "carcinoma", "lymphoma", "leukemia", "leukaemia",
                       "myeloma", "hodgkin"],
          "exclude": ["suspected", "history of", "benign", "screening", "in situ",
                      "secondary"]}),
        ("ca_breast", "Breast cancer", {"codes": ["254837009"]}),
        ("ca_colorectal", "Colorectal cancer",
         {"keywords": ["colon", "rectum", "colorectal"],
          "exclude": ["polyp", "suspected", "benign", "history"],
          "require": ["malignant", "carcinoma"]}),
        ("ca_lung", "Lung cancer",
         {"codes": ["254637007", "254632001", "424132000", "425048006", "422968005",
                    "423121009", "67811000119102", "67841000119103"]}),
        ("ca_prostate", "Prostate cancer", {"codes": ["399068003", "126906006"], "sex": "M"}),
        ("ca_thyroid", "Thyroid cancer", {"codes": ["363478007"]}),
        ("ca_lymphoma", "Lymphoma (Hodgkin & non-Hodgkin)",
         {"codes": ["118601006", "118599009"]}),
        ("ca_leukaemia", "Leukaemia", {"codes": ["91861009", "91857003", "93143009"]}),
        ("ca_stomach", "Stomach cancer", {"codes": ["363349007"]}),
        ("ca_liver", "Liver cancer", {"codes": ["93870000"]}),
        ("ca_gyn", "Ovarian / cervical cancer", {"codes": ["363443007", "363354003"],
                                                 "sex": "F"}),
    ],
    "Other chronic": [
        ("vitd", "Vitamin D deficiency", {"codes": ["34713006"]}),
        ("osteoporosis", "Osteoporosis", {"codes": ["64859006"]}),
        ("osteoarthritis", "Osteoarthritis", {"codes": ["239873007", "239872002", "201834006"]}),
        ("gout", "Gout", {"codes": ["90560007"]}),
        ("gerd", "Gastro-oesophageal reflux disease", {"codes": ["235595009"]}),
        ("glaucoma", "Glaucoma", {"codes": ["84494001"]}),
        ("osa", "Obstructive sleep apnoea", {"codes": ["78275009"]}),
        ("gallstones", "Gallstones", {"codes": ["235919008"]}),
        ("pcos", "Polycystic ovary syndrome", {"codes": ["69878008"], "sex": "F"}),
    ],
}

# Physiological measurements taken from observations.csv (latest value per adult)
MEASURES = {
    "bmi": {"code": "39156-5", "label": "Body mass index"},
    "sbp": {"code": "8480-6", "label": "Systolic blood pressure"},
    "dbp": {"code": "8462-4", "label": "Diastolic blood pressure"},
    "hba1c": {"code": "4548-4", "label": "HbA1c"},
    "chol": {"code": "2093-3", "label": "Total cholesterol"},
    "smoking": {"code": "72166-2", "label": "Tobacco smoking status"},
}

# Ground-truth columns (ground_truth_attributes.csv) for true-vs-recorded comparison
TRUTH = [
    ("Hypertension", "HYPERTENSION", "hypertension"),
    ("Type 2 diabetes", "DIABETES", "t2dm"),
    ("Prediabetes", "PREDIABETES", "prediabetes"),
    ("Dyslipidaemia", "OMAN_DYSLIPIDEMIA", "dyslipidaemia"),
    ("Fatty liver (MASLD)", "OMAN_MASLD", "masld"),
    ("Chronic hepatitis B", "OMAN_TRUE_HEPATITIS_B", "hbv"),
    ("Chronic hepatitis C", "OMAN_TRUE_HEPATITIS_C", "hcv"),
    ("Vitamin D deficiency", "OMAN_VITAMIN_D_DEFICIENCY", "vitd"),
    ("Iron-deficiency anaemia", "OMAN_IRON_DEFICIENCY_ANEMIA", "ida"),
    ("Depression", "OMAN_TRUE_MAJOR_DEPRESSIVE_DISORDER", "depression"),
    ("Generalised anxiety", "OMAN_TRUE_GENERALIZED_ANXIETY_DISORDER", "anxiety"),
    ("Glaucoma", "OMAN_TRUE_GLAUCOMA", "glaucoma"),
    ("GERD", "OMAN_TRUE_GERD", "gerd"),
    ("Sickle-cell trait", "OMAN_SICKLE_CELL_TRAIT", "sct"),
    ("Beta-thalassaemia trait", "OMAN_BETA_THAL_TRAIT", "btt"),
    ("Alpha-thalassaemia trait", "OMAN_ALPHA_THAL_TRAIT", "alpha_thal"),
    ("G6PD deficiency", "OMAN_G6PD_DEFICIENCY", "g6pd"),
]

IMMUNIZATION_GROUPS = {  # label -> (CVX codes, doses required)
    "BCG": (["19"], 1),
    "Hepatitis B (3 doses)": (["08"], 3),
    "DTaP (3 doses)": (["20"], 3),
    "Polio OPV/IPV (3 doses)": (["02", "10"], 3),
    "Hib (3 doses)": (["49"], 3),
    "Pneumococcal PCV13 (3 doses)": (["133"], 3),
    "Rotavirus (2 doses)": (["119"], 2),
    "MMR (1 dose)": (["03"], 1),
    "MMR (2 doses)": (["03"], 2),
}
