import pytest

from omansynth.build.patching import validate_module
from omansynth.build.templates import chronic_module, genotype_frequencies, onset_bands


def test_onset_bands_clip_negative_increments():
    bands = onset_bands([0, 20, 40, 60], [0.0, 0.1, 0.08, 0.3])
    assert bands == [(0.0, 20, pytest.approx(0.1)), (40, 60, pytest.approx(0.2))]


def test_chronic_module_masses_sum_to_one():
    spec = {"name": "t", "condition": {"code": "1", "display": "x"},
            "onset": {"ages": [0, 30, 60], "male": [0, 0.1, 0.3], "female": [0, 0.2, 0.4]},
            "diagnosis": {"at_onset": 0.5, "annual": {"<40": 0.1, ">=40": 0.2}}}
    m = chronic_module("t", spec)
    validate_module(m)
    for br in m["states"]["Initial"]["complex_transition"]:
        assert sum(d["distribution"] for d in br["distributions"]) == pytest.approx(1.0)
    male = next(b for b in m["states"]["Initial"]["complex_transition"]
                if b["condition"].get("gender") == "M")
    assert 1 - [d for d in male["distributions"] if d["transition"] == "Terminal"][0][
        "distribution"] == pytest.approx(0.3)


def test_inbreeding_raises_homozygosity():
    hw = genotype_frequencies(0.03, 0.0)["F"]["affected"]
    inbred = genotype_frequencies(0.03, 0.0625)["F"]["affected"]
    assert inbred > 2 * hw
