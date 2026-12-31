import pytest
from src.payment_investigation import SCENARIO, demo, investigate


def policy(rev):
    return {"revision": rev, "source": "policy", "scenario": SCENARIO, "max_credits": 1}


def test_review_distinguishes_ledger_outcomes():
    assert demo("a", deduplicate=False).decision == "fail"
    assert demo("a", deduplicate=True).decision == "verified"


def test_stale_policy_stops_before_probe():
    result = investigate("b", read_policy=lambda rev: {"revision": "a"}, run_probe=None)
    assert result.decision == "human_review_required"
    assert result.trace == ["read_policy"]


def test_budget_and_stale_probe():
    result = investigate("b", read_policy=policy, run_probe=None, budget=1)
    assert result.trace == ["read_policy"]
    assert result.decision == "human_review_required"
    result = investigate("b", read_policy=policy, run_probe=lambda rev: {"revision": "a"})
    assert result.decision == "human_review_required"
    assert "run_probe" not in result.evidence


def test_resume_does_not_repeat_policy_lookup(tmp_path):
    path = tmp_path / "policy.json"
    result = demo("a", deduplicate=False, checkpoint=path, pause_after_policy=True)
    assert result.decision == "paused"
    result = investigate("a", read_policy=None, checkpoint=path,
                         run_probe=lambda rev: {"revision": rev, "source": "probe", "scenario": SCENARIO,
                                                "after_retry": {"credits": 2}})
    assert result.trace == ["run_probe"] and result.reused == ["read_policy"]
    assert result.decision == "fail"
    with pytest.raises(ValueError):
        demo("b", deduplicate=True, checkpoint=path)


def test_timeout_is_not_a_pass():
    def timeout(rev):
        raise TimeoutError

    result = investigate("a", read_policy=policy,
                         run_probe=timeout)
    assert result.decision == "human_review_required"


@pytest.mark.parametrize("field", ["source", "scenario", "revision"])
def test_wrong_provenance_is_rejected(field):
    result = investigate("a", read_policy=lambda rev: {**policy(rev), field: "wrong"}, run_probe=None)
    assert result.decision == "human_review_required" and not result.evidence
