"""Paired synthetic payment evaluation. Live calls require explicit opt-in."""
import argparse
import hashlib
import json
import math
from collections import Counter
from time import perf_counter

from src.agent_workflow import run_agent_workflow
from src.decision_audit import score_decision
from src.eval_framework import DEFAULT_RULES_PATH, EvalSample
from src.gate_analyzer import load_gate_rules
from src.llm_risk_classifier import LLMRiskClassifier
from src.payment_eval import FAULTS, evaluate_selection


class MeteredClassifier(LLMRiskClassifier):
    def classify(self, change_text, rules):
        result, self.usage = self.classify_with_usage(change_text, rules)
        return result


def cases():
    import inspect
    from src.payment_checks import SimulatedPayment

    for target, fault in FAULTS.items():
        for variant, note in (("plain", ""), ("renamed", "# no business behavior changed\n")):
            for defective in (True, False):
                source = inspect.getsource(SimulatedPayment).replace("SimulatedPayment", "ProviderCallback")
                if defective:
                    source += "\n" + inspect.getsource(fault).replace(fault.__name__, "Payment").replace(
                        "SimulatedPayment", "ProviderCallback")
                else:
                    source += "\nclass Payment(ProviderCallback):\n    pass\n"
                if variant == "renamed":
                    source = source.replace("ProviderCallback", "PaymentHandler").replace("event_id", "key")
                name = f"{target}/{variant}/{'fault' if defective else 'control'}"
                context = {
                    "duplicate": "The same event may arrive twice. Credit exactly once.",
                    "late_pending": "A pending event may arrive after settlement. Keep paid state.",
                    "refund_then_replay": "A success may arrive after refund. Keep refunded state.",
                }
                change = "# " + context[target] + "\n" + note + source
                sample = EvalSample(name, change, [], "high" if defective else "low",
                                    "human_review_required" if defective else "pass", defective)
                yield target, sample


def benchmark(mode="keyword", repeats=1, rates=None, classifier=None):
    if mode not in ("keyword", "llm", "hybrid") or repeats < 1:
        raise ValueError("Invalid mode or repeat count")
    rules = load_gate_rules(str(DEFAULT_RULES_PATH))
    samples = list(cases())
    rows = []
    for trial in range(1, repeats + 1):
        for target, sample in samples:
            start = perf_counter()
            workflow = run_agent_workflow(sample.input_text, rules, classifier_mode=mode,
                                          llm_classifier=classifier)
            row = score_decision(sample, workflow, mode)
            row.update(trial=trial, latency_ms=(perf_counter() - start) * 1000,
                       family=target, cost_usd=None)
            if mode != "keyword" and classifier is not None:
                usage = classifier.usage
                row.update(model=usage.model, input_tokens=usage.prompt_tokens,
                           output_tokens=usage.completion_tokens)
                if rates and usage.total_tokens:
                    row["cost_usd"] = (rates[0] * usage.prompt_tokens +
                                       rates[1] * usage.completion_tokens) / 1e6
            if sample.expected_review_required:
                row["probe"] = evaluate_selection(workflow.regression_pack, target, FAULTS[target])
            rows.append(row)
    valid = [r for r in rows if not r["fallback"]]
    faults = [r for r in valid if "probe" in r]
    controls = [r for r in valid if "probe" not in r]
    return {
        "dataset_sha256": hashlib.sha256(json.dumps(
            [(s.name, s.input_text) for _, s in samples]).encode()).hexdigest(),
        "rules_sha256": hashlib.sha256(DEFAULT_RULES_PATH.read_bytes()).hexdigest(),
        "mode": mode, "repeats": repeats, "fallback_count": len(rows) - len(valid),
        "fault_trials": len(faults), "control_trials": len(controls),
        "outcomes": dict(Counter(r["probe"]["outcome"] for r in faults)),
        "unsafe_passes": sum(r["unsafe_pass"] for r in faults),
        "missed_reviews": sum(r["missed_review"] for r in faults),
        "excess_reviews": sum(r["excess_review"] for r in controls),
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Make paid model calls")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--usd-per-million", nargs=2, type=float, metavar=("INPUT", "OUTPUT"))
    args = parser.parse_args()
    if args.repeats < 1 or any(not math.isfinite(x) or x < 0 for x in args.usd_per_million or []):
        parser.error("Invalid repeats or rates")
    results = [benchmark()]
    if args.live:
        classifier = MeteredClassifier()
        if not classifier.is_available():
            parser.error("Live evaluation requires OPENAI_API_KEY")
        for mode in ("llm", "hybrid"):
            results.append(benchmark(mode, args.repeats, args.usd_per_million, classifier))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
