from copy import deepcopy
import pytest
from src.payment_benchmark import benchmark
from src.payment_regression import compare, snapshot


def test_new_unsafe_pass_is_localized():
    before = snapshot(benchmark())
    after = deepcopy(before)
    name = "duplicate/plain/fault"
    row = after["cases"][name]
    row.update(decision=["pass", False, False], unsafe_pass=True, missed_review=True)
    change, = compare(before, after)
    assert change["case"] == name and change["first_difference"] == "decision"
    assert "unsafe_pass" in change["regressions"]


def test_lost_detection_and_dataset_drift():
    before = snapshot(benchmark())
    after = deepcopy(before)
    row = next(v for v in after["cases"].values() if v["execution"] == "detected")
    row.update(selection=[], execution="uncovered")
    change, = compare(before, after)
    assert change["first_difference"] == "selection"
    assert "lost_detection" in change["regressions"]
    after["dataset_sha256"] = "different"
    with pytest.raises(ValueError):
        compare(before, after)
