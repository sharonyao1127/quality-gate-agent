"""Local payment fixture. No network calls or execution of submitted patches."""
from dataclasses import dataclass, field


@dataclass
class PaymentServices:
    deduplicate: bool = True
    ledger: list[str] = field(default_factory=list)
    order_status: str = "pending"
    provider_events: set[str] = field(default_factory=set)

    def callback(self, transaction_id: str, *, order_timeout: bool = False):
        self.provider_events.add(transaction_id)
        if not self.deduplicate or transaction_id not in self.ledger:
            self.ledger.append(transaction_id)
        if order_timeout:
            raise TimeoutError("Order update timed out after ledger commit")
        self.order_status = "paid"

    def snapshot(self):
        return {
            "credits": len(self.ledger),
            "order": self.order_status,
            "reconciled": sorted(self.ledger) == sorted(self.provider_events),
        }


def replay_timeout(*, deduplicate: bool):
    services = PaymentServices(deduplicate=deduplicate)
    try:
        services.callback("tx-1", order_timeout=True)
    except TimeoutError:
        partial = services.snapshot()
    else:
        raise RuntimeError("Expected a partial failure")
    services.callback("tx-1")
    return {"after_timeout": partial, "after_retry": services.snapshot()}
