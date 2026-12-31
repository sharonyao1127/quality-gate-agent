"""Evaluate test selection against trusted synthetic faults, never submitted code."""
from dataclasses import asdict

from src.payment_checks import SimulatedPayment, verify_payment
from src.payment_report import selected_scenarios


class DuplicateCredit(SimulatedPayment):
    def success(self, event_id):
        self.seen.clear()
        super().success(event_id)


class LatePending(SimulatedPayment):
    def pending(self):
        self.state = "pending"


class RefundOverwrite(SimulatedPayment):
    def success(self, event_id):
        super().success(event_id)
        self.state = "paid"


FAULTS = {"duplicate": DuplicateCredit, "late_pending": LatePending,
          "refund_then_replay": RefundOverwrite}


def evaluate_selection(pack, target, faulty):
    selected, unsupported = selected_scenarios(pack)
    if not selected:
        return {"outcome": "uncovered", "unsupported": unsupported, "evidence": []}
    broken = verify_payment(faulty, selected)
    fixed = verify_payment(SimulatedPayment, selected)
    if not all(item.passed for item in fixed):
        outcome = "invalid_control"
    elif target not in selected:
        outcome = "uncovered"
    elif any(item.scenario == target and not item.passed for item in broken):
        outcome = "detected"
    else:
        outcome = "missed"
    return {"outcome": outcome, "unsupported": unsupported,
            "evidence": [{"fault": asdict(a), "fixed": asdict(b)}
                         for a, b in zip(broken, fixed)]}
