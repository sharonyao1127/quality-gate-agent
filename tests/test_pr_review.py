import pytest
from src.github_client import GitHubPullRequest
from src.pr_review import review_summary


PR = GitHubPullRequest("owner", "repo", 3)
HEAD = "a" * 40
FEEDBACK = {"pr": "owner/repo#3", "head": HEAD, "verdict": "missed_risk"}


def test_review_only_applies_to_matching_head():
    assert "missed risk" in review_summary(PR, HEAD, FEEDBACK)
    stale = review_summary(PR, "b" * 40, FEEDBACK)
    assert "stale" in stale and "missed risk" not in stale
    assert "Pending" in review_summary(PR, HEAD)


def test_reject_invalid_feedback():
    for invalid in ({"pr": "other/repo#3"}, {"verdict": "approved"}):
        with pytest.raises(ValueError):
            review_summary(PR, HEAD, {**FEEDBACK, **invalid})
