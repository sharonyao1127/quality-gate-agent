from src.payment_report import render_payment_report
from src.payment_checks import SimulatedPayment


def test_selected_checks():
    report = render_payment_report({"required_checks": [{"id": "delayed_callback_check"}]})
    assert report.count("PASS") == 3
    assert "duplicate:" not in report
    assert "PR code not executed" in report


def test_unsupported_checks():
    for checks in ([], [{"id": "status_display_check"}]):
        report = render_payment_report({"required_checks": checks})
        assert "not verified" in report.lower()
        assert "PASS" not in report


def test_failure_evidence():
    class Broken(SimulatedPayment):
        def success(self, event_id):
            self.seen.clear()
            super().success(event_id)

    report = render_payment_report({"required_checks": [{"id": "duplicate_request_check"}]}, Broken)
    assert "FAIL" in report
    assert "observed ('paid', 2, 0)" in report
