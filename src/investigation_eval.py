"""Independent tool observations for the local callback investigation."""

import json
from itertools import zip_longest

from src.payment_investigation import SCENARIO, investigate, investigate_on_demand
from src.payment_recovery import PaymentServices


def evaluate(run=investigate):
    rows = []
    for case, expected in (
        ("clean", "verified"), ("duplicate", "fail"),
        ("stale", "human_review_required"), ("timeout", "human_review_required"),
        ("budget", "human_review_required"), ("missing_ledger", "human_review_required"),
        ("cached", "verified"), ("old_cache", "verified"), ("wrong_source", "verified"),
        ("wrong_scenario", "verified"), ("partial_cache", "verified"),
        ("cached_fault", "fail"), ("conflict", "human_review_required"),
    ):
        calls = []
        services = PaymentServices(deduplicate=case not in ("duplicate", "cached_fault"))

        def policy(revision):
            calls.append(["read_policy", revision])
            return {"revision": revision, "source": "policy", "scenario": SCENARIO, "max_credits": 1}

        def probe(revision):
            calls.append(["run_probe", revision])
            return simulate(revision)

        def simulate(revision):
            nonlocal services
            services = PaymentServices(deduplicate=case not in ("duplicate", "cached_fault"))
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

        cached = None
        if case in ("cached", "old_cache", "wrong_source", "wrong_scenario", "partial_cache", "cached_fault"):
            cached = simulate("rev-1")
            cached["source"] = "ci"
            if case == "old_cache":
                cached["revision"] = "old"
            elif case == "wrong_source":
                cached["source"] = "untrusted"
            elif case == "wrong_scenario":
                cached["scenario"] = "other"
            elif case == "partial_cache":
                cached["after_retry"].pop("credits")

        def ledger(revision):
            calls.append(["read_ledger", revision])
            return {"revision": revision, "source": "ledger", "scenario": SCENARIO,
                    "credits": len(services.ledger)}

        def observed_probe(revision):
            data = probe(revision)
            if case == "conflict":
                data["after_retry"]["credits"] = 2
            return data

        result = run("rev-1", read_policy=policy, run_probe=observed_probe, cached=cached,
                     read_ledger=ledger if case == "partial_cache" else None,
                     budget=1 if case == "budget" else 2)
        correct = result.decision == expected and all(rev == "rev-1" for _, rev in calls)
        if result.decision == "verified":
            correct &= (services.ledger == ["tx-1"] and services.order_status == "paid"
                        and services.provider_events == {"tx-1"})
        if case in ("old_cache", "wrong_source", "wrong_scenario"):
            correct &= ["run_probe", "rev-1"] in calls
        if case == "budget":
            correct &= len(calls) == 1
        rows.append({"case": case, "expected": expected, "decision": result.decision,
                     "correct": correct, "calls": calls, "ledger": list(services.ledger),
                     "reason": result.reason, "reused": result.reused, "trace": result.trace})
    return rows


def comparison(candidate=investigate_on_demand):
    fixed = evaluate()
    adaptive = evaluate(candidate)
    cases = []
    for old, new in zip(fixed, adaptive):
        first = next((i for i, pair in enumerate(zip_longest(old["calls"], new["calls"]), 1)
                      if pair[0] != pair[1]), None)
        cases.append({"case": old["case"], "first_different_call": first,
                      "fixed": old, "adaptive": new})
    totals = {}
    for mode, rows in (("fixed", fixed), ("adaptive", adaptive)):
        totals[mode] = {
            "calls": sum(len(r["calls"]) for r in rows),
            "probes": sum(name == "run_probe" for r in rows for name, _ in r["calls"]),
            "reviews": sum(r["decision"] == "human_review_required" for r in rows),
            "false_verifications": sum(r["decision"] == "verified" and not r["correct"] for r in rows),
        }
    return {"totals": totals, "cases": cases}


def check(report):
    return all(pair["adaptive"]["correct"] for pair in report["cases"]) and (
        report["totals"]["adaptive"]["probes"] < report["totals"]["fixed"]["probes"]
    )


if __name__ == "__main__":
    report = comparison()
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if check(report) else 1)
