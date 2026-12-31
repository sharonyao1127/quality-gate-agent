"""Bounded evidence collection for the payment callback review demo."""
from dataclasses import dataclass
from typing import Callable

from src.payment_recovery import replay_timeout


@dataclass(frozen=True)
class Review:
    revision: str
    decision: str
    reason: str
    trace: list[str]
    evidence: dict


def investigate(revision: str, *, read_policy: Callable, run_probe: Callable, budget: int = 2):
    """Read only the evidence needed for this particular risk hypothesis."""
    if not revision.strip() or budget < 0:
        raise ValueError("Expected a revision and a nonnegative budget")
    trace = []
    evidence = {}

    def finish(decision, reason):
        return Review(revision, decision, reason, trace, evidence)

    for name, tool in (("read_policy", read_policy), ("run_probe", run_probe)):
        if len(trace) >= budget:
            return finish("human_review_required", "Tool budget exhausted")
        trace.append(name)
        try:
            result = tool(revision)
        except (TimeoutError, OSError):
            return finish("human_review_required", f"{name} unavailable")
        if not isinstance(result, dict) or result.get("revision") != revision:
            return finish("human_review_required", f"{name} missing or stale")
        evidence[name] = result
        if name == "read_policy" and result.get("max_credits") != 1:
            return finish("human_review_required", "Missing single-credit policy")

    observed = evidence["run_probe"].get("after_retry")
    if not isinstance(observed, dict) or type(observed.get("credits")) is not int:
        return finish("human_review_required", "Incomplete ledger evidence")
    if observed["credits"] != 1:
        return finish("fail", "Single-credit policy violated")
    if observed.get("order") != "paid" or observed.get("reconciled") is not True:
        return finish("human_review_required", "Order or reconciliation unresolved")
    return finish("verified", "Callback replay passed; other release checks remain independent")


def demo(revision: str, *, deduplicate: bool):
    return investigate(
        revision,
        read_policy=lambda rev: {"revision": rev, "max_credits": 1},
        run_probe=lambda rev: {"revision": rev, **replay_timeout(deduplicate=deduplicate)},
    )
