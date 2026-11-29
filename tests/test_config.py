"""Configuration sanity: generated modules build and validate without Synthea."""
import yaml

from omansynth.build.genetics import build_genetics_modules, expected_prevalence
from omansynth.build.patching import validate_module
from omansynth.build.templates import chronic_module
from omansynth.paths import EPI


def test_chronic_conditions_build():
    for key, spec in yaml.safe_load(open(EPI / "chronic_conditions.yaml")).items():
        validate_module(chronic_module(key, spec))


def test_genetics_build_and_targets():
    cfg = yaml.safe_load(open(EPI / "genetics.yaml"))
    for m in build_genetics_modules(cfg).values():
        validate_module(m)
    e = expected_prevalence(cfg, "omani")
    assert 0.045 < e["AS"] < 0.065           # sickle-cell trait 4.8-6.0%
    assert 0.002 < e["SS"] + e["SB"] < 0.003  # SCD 0.2-0.3%
    assert 0.02 < e["AB"] < 0.026             # beta-thal trait 2.0-2.6%


def test_consanguinity_matches_steps():
    c = yaml.safe_load(open(EPI / "genetics.yaml"))["consanguinity"]["omani"]
    assert abs(c["first_cousin"] + c["second_cousin_or_distant"] - 0.47) < 0.005
    assert abs(c["first_cousin"] + c["second_cousin_or_distant"] + c["none"] - 1) < 1e-9
