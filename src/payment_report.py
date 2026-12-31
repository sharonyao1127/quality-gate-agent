from src.payment_checks import SimulatedPayment, verify_payment


def render_payment_report(pack, factory=SimulatedPayment):
    """Only run trusted adapters supplied by the caller, never PR code."""
    scenarios = {
        "duplicate_request_check": {"duplicate"},
        "delayed_callback_check": {"late_pending", "refund_then_replay", "replay_then_refund"},
    }
    ids = [check["id"] for check in pack["required_checks"]]
    selected = set().union(*(scenarios.get(key, set()) for key in ids))
    lines = ["### Payment simulation (PR code not executed)",
             "Snapshot: state, credits, refunds."]
    if not ids:
        lines.append("- Not verified: no recommended checks.")
    for key in ids:
        if key not in scenarios:
            lines.append(f"- {key}: not verified (no simulator).")
    if selected:
        for item in verify_payment(factory, selected):
            status = "PASS" if item.passed else "FAIL"
            lines.append(f"- {item.scenario}: {status}; expected {item.expected}, observed {item.actual}")
    return "\n".join(lines)
