from src.payment_checks import SimulatedPayment, verify_payment


def test_reference_payment():
    results = verify_payment(SimulatedPayment)
    assert len(results) == 4
    assert all(item.passed for item in results)


def test_duplicate_credit_detected():
    class Broken(SimulatedPayment):
        def success(self, event_id):
            self.seen.clear()
            super().success(event_id)

    results = verify_payment(Broken)
    assert results[0].actual == ("paid", 2, 0)
    assert not results[0].passed
    assert not results[3].passed


def test_late_pending_detected():
    class Broken(SimulatedPayment):
        def pending(self):
            self.state = "pending"

    assert not verify_payment(Broken)[1].passed


def test_refund_overwrite_detected():
    class Broken(SimulatedPayment):
        def success(self, event_id):
            super().success(event_id)
            self.state = "paid"

    assert not verify_payment(Broken)[2].passed
