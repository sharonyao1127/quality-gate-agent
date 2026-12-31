"""Compare deterministic payment runs against a reviewed baseline."""
import json
from pathlib import Path

from src.payment_benchmark import benchmark


BASELINE = Path(__file__).resolve().parents[1] / "eval_dataset" / "payment_baseline.json"


def snapshot(report):
    if report["mode"] != "keyword" or report["repeats"] != 1 or report["fallback_count"]:
        raise ValueError("Expected one offline keyword run")
    return {
        "dataset_sha256": report["dataset_sha256"],
        "rules_sha256": report["rules_sha256"],
        "cases": {
            row["case"]: {
                "classification": [row["level"], row["rules"]],
                "decision": [row["action"], row["review"], row["strict_block"]],
                "selection": row["checks"],
                "execution": row.get("probe", {}).get("outcome"),
                "unsafe_pass": row["unsafe_pass"],
                "missed_review": row["missed_review"],
                "missed_block": row["missed_block"],
            } for row in report["rows"]
        },
    }


def compare(before, after):
    if before["dataset_sha256"] != after["dataset_sha256"] or before["cases"].keys() != after["cases"].keys():
        raise ValueError("Dataset changed; review the new baseline")
    changes = []
    for name, old in before["cases"].items():
        new = after["cases"][name]
        first = next((step for step in ("classification", "decision", "selection", "execution")
                      if old[step] != new[step]), None)
        regressions = [key for key in ("unsafe_pass", "missed_review", "missed_block")
                       if new[key] and not old[key]]
        if old["execution"] == "detected" and new["execution"] != "detected":
            regressions.append("lost_detection")
        if new["execution"] == "invalid_control":
            regressions.append("invalid_control")
        if first or regressions:
            changes.append({"case": name, "first_difference": first, "regressions": regressions})
    return changes


def main():
    before = json.loads(BASELINE.read_text(encoding="utf-8"))
    after = snapshot(benchmark())
    changes = compare(before, after)
    print(json.dumps({"changes": changes, "current": after}, indent=2))
    if any(change["regressions"] for change in changes):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
