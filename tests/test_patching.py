import pytest

from omansynth.build.patching import apply_ops, disabled_module, op_thin, validate_module


def toy():
    return {"name": "toy", "states": {
        "Initial": {"type": "Initial", "distributed_transition": [
            {"transition": "Sick", "distribution": 0.2},
            {"transition": "Terminal", "distribution": 0.8}]},
        "Loop": {"type": "Delay", "exact": {"quantity": 1, "unit": "months"},
                 "distributed_transition": [
                     {"transition": "Sick", "distribution": {"attribute": "risk", "default": 0.1}},
                     {"transition": "Loop", "distribution": 1}]},
        "Sick": {"type": "Simple", "direct_transition": "Terminal"},
        "Terminal": {"type": "Terminal"}}}


def test_scale_rebalances():
    m = apply_ops(toy(), [{"op": "scale", "to": "Sick", "factor": 0.5, "states": ["Initial"]}])
    d = {x["transition"]: x["distribution"] for x in m["states"]["Initial"]["distributed_transition"]}
    assert d["Sick"] == pytest.approx(0.1)
    assert d["Sick"] + d["Terminal"] == pytest.approx(1.0)


def test_thin_inserts_gate_for_attribute_risk():
    m = toy()
    op_thin(m, to="Sick", factor=0.3, states=["Loop"], gate_name="Gate")
    validate_module(m)
    gate = m["states"]["Gate"]["distributed_transition"]
    assert gate[0] == {"transition": "Sick", "distribution": 0.3}
    assert gate[1]["transition"] == "Loop"


def test_validate_rejects_dangling_transition():
    m = toy()
    m["states"]["Sick"]["direct_transition"] = "Nowhere"
    with pytest.raises(ValueError):
        validate_module(m)


def test_disabled_module_is_valid():
    validate_module(disabled_module("x.json", "reason"))
