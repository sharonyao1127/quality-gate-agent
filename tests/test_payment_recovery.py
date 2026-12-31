from src.payment_recovery import replay_timeout


def test_order_timeout_and_retry():
    result = replay_timeout(deduplicate=True)
    assert result["after_timeout"] == {"credits": 1, "order": "pending", "reconciled": True}
    assert result["after_retry"] == {"credits": 1, "order": "paid", "reconciled": True}


def test_paid_order_can_hide_duplicate_credit():
    result = replay_timeout(deduplicate=False)
    assert result["after_retry"] == {"credits": 2, "order": "paid", "reconciled": False}
