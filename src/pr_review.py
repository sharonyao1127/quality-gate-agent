import re


def review_summary(pr, head, feedback=None):
    """Keep local reviewer decisions scoped to one repository, PR and revision."""
    if not re.fullmatch(r"[a-f0-9]{40}", head):
        raise ValueError("Invalid PR head")
    target = f"{pr.owner}/{pr.repo}#{pr.number}"
    summary = f"### Review for {target} at `{head}`"
    if feedback is None:
        return summary + "\nPending human review."
    if not isinstance(feedback, dict) or feedback.get("pr") != target:
        raise ValueError("Review belongs to another PR")
    if feedback.get("head") != head:
        return summary + "\nPrevious review is stale. Re-review required."
    verdict = feedback.get("verdict")
    if verdict not in ("confirmed", "false_positive", "missed_risk"):
        raise ValueError("Unsupported review verdict")
    return summary + "\nLocal reviewer feedback: " + verdict.replace("_", " ")
