"""Bounded evidence collection for the payment callback review demo."""
from dataclasses import dataclass, field
from typing import Callable
import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from dataclasses import asdict

from src.payment_recovery import replay_timeout

SCENARIO = "order_timeout_after_ledger_commit"


def valid_evidence(data, revision, source):
    return (isinstance(data, dict) and data.get("revision") == revision
            and data.get("scenario") == SCENARIO and data.get("source") == source)


@dataclass(frozen=True)
class Review:
    revision: str
    decision: str
    reason: str
    trace: list[str]
    evidence: dict
    reused: list[str] = field(default_factory=list)


def investigate(revision: str, *, read_policy: Callable, run_probe: Callable, budget: int = 2,
                checkpoint: Path = None, pause_after_policy: bool = False,
                cached=None, read_ledger=None, adaptive=False):
    """Read only the evidence needed for this particular risk hypothesis."""
    if not revision.strip() or budget < 0:
        raise ValueError("Expected a revision and a nonnegative budget")
    trace = []
    evidence = {}
    reused = []
    if checkpoint and checkpoint.exists():
        saved = json.loads(checkpoint.read_text(encoding="utf-8"))
        if not valid_evidence(saved, revision, "policy") or type(saved.get("max_credits")) is not int or saved["max_credits"] != 1:
            raise ValueError("Checkpoint does not match this revision and policy")
        evidence["read_policy"] = saved
        reused.append("read_policy")

    def finish(decision, reason):
        return Review(revision, decision, reason, trace, evidence, reused)

    tools = [("read_policy", read_policy), ("run_probe", run_probe)]
    if adaptive and read_ledger is not None:
        tools.append(("read_ledger", read_ledger))
    for name, tool in tools:
        if name in evidence:
            continue
        if (name == "run_probe" and adaptive and valid_evidence(cached, revision, "ci")
                and isinstance(cached.get("after_retry"), dict)):
            evidence[name] = cached
            reused.append("ci")
            continue
        if name == "read_ledger":
            state = evidence["run_probe"].get("after_retry")
            if not isinstance(state, dict) or "credits" in state or state.get("order") != "paid":
                continue
        if len(trace) + int("read_policy" in reused) >= budget:
            return finish("human_review_required", "Tool budget exhausted")
        trace.append(name)
        try:
            result = tool(revision)
        except (TimeoutError, OSError):
            return finish("human_review_required", f"{name} unavailable")
        source = {"read_policy": "policy", "run_probe": "probe", "read_ledger": "ledger"}[name]
        if not valid_evidence(result, revision, source):
            return finish("human_review_required", f"{name} missing or stale")
        evidence[name] = result
        if name == "read_policy" and (type(result.get("max_credits")) is not int or result["max_credits"] != 1):
            return finish("human_review_required", "Missing single-credit policy")
        if name == "read_policy" and checkpoint:
            with NamedTemporaryFile(mode="w", dir=checkpoint.parent, delete=False) as handle:
                json.dump(result, handle)
            Path(handle.name).replace(checkpoint)
            if pause_after_policy:
                return finish("paused", "Policy saved; resume to run the probe")

    observed = evidence["run_probe"].get("after_retry")
    if "read_ledger" in evidence:
        observed = {**observed, "credits": evidence["read_ledger"].get("credits")}
    if not isinstance(observed, dict) or type(observed.get("credits")) is not int:
        return finish("human_review_required", "Incomplete ledger evidence")
    if observed["credits"] < 0 or (observed["credits"] > 1 and observed.get("reconciled") is True):
        return finish("human_review_required", "Contradictory ledger evidence")
    if observed["credits"] != 1:
        return finish("fail", "Single-credit policy violated")
    if observed.get("order") != "paid" or observed.get("reconciled") is not True:
        return finish("human_review_required", "Order or reconciliation unresolved")
    return finish("verified", "Callback replay passed; other release checks remain independent")


def investigate_on_demand(revision, **options):
    """Cached evidence must come from a trusted adapter, never from the change text."""
    return investigate(revision, adaptive=True, **options)


def demo(revision: str, *, deduplicate: bool, **options):
    return investigate(
        revision,
        read_policy=lambda rev: {"revision": rev, "source": "policy", "scenario": SCENARIO, "max_credits": 1},
        run_probe=lambda rev: {"revision": rev, "source": "probe", "scenario": SCENARIO,
                               **replay_timeout(deduplicate=deduplicate)},
        **options,
    )


def main():
    parser = argparse.ArgumentParser(description="Investigate a synthetic callback replay")
    parser.add_argument("revision")
    parser.add_argument("--fault", action="store_true")
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--pause", action="store_true")
    args = parser.parse_args()
    if args.pause and not args.checkpoint:
        parser.error("--pause requires --checkpoint")
    result = demo(args.revision, deduplicate=not args.fault, checkpoint=args.checkpoint,
                  pause_after_policy=args.pause)
    print(json.dumps(asdict(result), indent=2))
    return {"verified": 0, "fail": 1, "human_review_required": 2, "paused": 3}[result.decision]


if __name__ == "__main__":
    raise SystemExit(main())
