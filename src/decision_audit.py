"""Audit a single classification under both gate policies."""
import hashlib
import json

from src.agent_workflow import run_agent_workflow
from src.eval_framework import DEFAULT_DATASET_PATH, DEFAULT_RULES_PATH, load_eval_dataset
from src.gate_analyzer import load_gate_rules
from src.gate_decision import decide_gate


def score_decision(sample, workflow, requested):
    analysis = workflow.analysis
    report = workflow.decision
    strict = decide_gate(analysis, strict=True)
    high = sample.expected_overall_level == "high"
    review = sample.expected_review_required
    fallback = requested != "keyword" and analysis.llm_result is None
    return {
        "case": sample.name,
        "requested": requested,
        "effective": "keyword" if fallback else requested,
        "fallback": fallback,
        "expected_level": sample.expected_overall_level,
        "level": analysis.overall_risk_level,
        "action": report.action,
        "expected_action": sample.expected_gate_action,
        "review": report.review_required,
        "strict_block": strict.merge_blocked,
        "missed_high": high and analysis.overall_risk_level != "high",
        "missed_review": None if review is None else review and not report.review_required,
        "missed_block": high and not strict.merge_blocked,
        "excess_review": None if review is None else not review and report.review_required,
        "unsafe_pass": review is True and report.action == "pass",
        "rules": sorted(match.id for match in analysis.matches),
        "checks": sorted(item["id"] for item in workflow.regression_pack["required_checks"]),
    }


def audit_dataset(path=DEFAULT_DATASET_PATH):
    rules = load_gate_rules(str(DEFAULT_RULES_PATH))
    samples = load_eval_dataset(path)
    if not samples or len({s.name for s in samples}) != len(samples):
        raise ValueError("Expected nonempty dataset with unique case names")
    rows = []
    for sample in samples:
        workflow = run_agent_workflow(sample.input_text, rules)
        rows.append(score_decision(sample, workflow, "keyword"))
    return {
        "dataset_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "rules_sha256": hashlib.sha256(DEFAULT_RULES_PATH.read_bytes()).hexdigest(),
        "rows": rows,
    }


if __name__ == "__main__":
    print(json.dumps(audit_dataset(), indent=2))
