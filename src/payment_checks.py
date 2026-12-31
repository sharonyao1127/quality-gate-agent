"""Trusted payment probes. Each scenario uses a fresh, isolated payment."""
from dataclasses import dataclass, field
from typing import Callable, Protocol


class Payment(Protocol):
    def success(self, event_id: str) -> None: ...
    def pending(self) -> None: ...
    def refund(self) -> None: ...
    def snapshot(self) -> tuple[str, int, int]: ...


@dataclass
class SimulatedPayment:
    state: str = "pending"
    credits: int = 0
    refunds: int = 0
    seen: set[str] = field(default_factory=set)

    def success(self, event_id: str) -> None:
        if event_id in self.seen or self.state == "refunded":
            return
        self.seen.add(event_id)
        self.credits += 1
        self.state = "paid"

    def pending(self) -> None:
        if self.state == "pending":
            self.state = "pending"

    def refund(self) -> None:
        if self.state == "paid":
            self.refunds += 1
            self.state = "refunded"

    def snapshot(self) -> tuple[str, int, int]:
        return self.state, self.credits, self.refunds


@dataclass(frozen=True)
class Evidence:
    scenario: str
    expected: tuple[str, int, int]
    actual: tuple[str, int, int]

    @property
    def passed(self) -> bool:
        return self.actual == self.expected


def verify_payment(factory: Callable[[], Payment], selected=None) -> list[Evidence]:
    """Replay deterministic event orders, including both refund interleavings."""
    results = []
    for name, events, expected in (
        ("duplicate", ("success", "success"), ("paid", 1, 0)),
        ("late_pending", ("success", "pending"), ("paid", 1, 0)),
        ("refund_then_replay", ("success", "refund", "success"), ("refunded", 1, 1)),
        ("replay_then_refund", ("success", "success", "refund"), ("refunded", 1, 1)),
    ):
        if selected is not None and name not in selected:
            continue
        payment = factory()
        for event in events:
            if event == "success":
                payment.success("event-1")
            elif event == "pending":
                payment.pending()
            else:
                payment.refund()
        results.append(Evidence(name, expected, payment.snapshot()))
    return results
