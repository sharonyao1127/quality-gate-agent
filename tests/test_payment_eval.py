import pytest
from src.payment_checks import SimulatedPayment
from src.payment_eval import FAULTS, evaluate_selection


def pack(key):
    return {"required_checks": [{"id": key}]}


@pytest.mark.parametrize("target", FAULTS)
def test_fault_and_control(target):
    key = "duplicate_request_check" if target == "duplicate" else "delayed_callback_check"
    result = evaluate_selection(pack(key), target, FAULTS[target])
    assert result["outcome"] == "detected"
    pair = next(p for p in result["evidence"] if p["fault"]["scenario"] == target)
    assert pair["fault"]["actual"] != pair["fixed"]["actual"]
    assert pair["fixed"]["actual"] == pair["fixed"]["expected"]


def test_missing_and_ineffective_selection():
    result = evaluate_selection(pack("status_display_check"), "duplicate", FAULTS["duplicate"])
    assert result["outcome"] == "uncovered" and not result["evidence"]
    result = evaluate_selection(pack("duplicate_request_check"), "duplicate", SimulatedPayment)
    assert result["outcome"] == "missed"
    result = evaluate_selection(pack("delayed_callback_check"), "duplicate", FAULTS["duplicate"])
    assert result["outcome"] == "uncovered"
