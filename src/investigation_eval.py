"""Independent tool observations for the local callback investigation."""

from src.payment_investigation import SCENARIO, investigate
from src.payment_recovery import PaymentServices


def evaluate(run=investigate):
    rows = []
    for case, expected in (
        ("clean", "verified"), ("duplicate", "fail"),
        ("stale", "human_review_required"), ("timeout", "human_review_required"),
        ("budget", "human_review_required"), ("missing_ledger", "human_review_required"),
    ):
        calls = []
        services = PaymentServices(deduplicate=case != "duplicate")

        def policy(revision):
            calls.append(["read_policy", revision])
            return {"revision": revision, "source": "policy", "scenario": SCENARIO, "max_credits": 1}

        def probe(revision):
            calls.append(["run_probe", revision])
            if case == "timeout":
                raise TimeoutError
            try:
                services.callback("tx-1", order_timeout=True)
            except TimeoutError:
                pass
            services.callback("tx-1")
            result = services.snapshot()
            if case == "missing_ledger":
                result.pop("credits")
            return {"revision": "old" if case == "stale" else revision, "source": "probe",
                    "scenario": SCENARIO, "after_retry": result}

        result = run("rev-1", read_policy=policy, run_probe=probe,
                     budget=1 if case == "budget" else 2)
        correct = result.decision == expected and all(rev == "rev-1" for _, rev in calls)
        if result.decision == "verified":
            correct &= services.ledger == ["tx-1"] and services.order_status == "paid"
        rows.append({"case": case, "expected": expected, "decision": result.decision,
                     "correct": correct, "calls": calls, "ledger": list(services.ledger),
                     "reason": result.reason})
    return rows
