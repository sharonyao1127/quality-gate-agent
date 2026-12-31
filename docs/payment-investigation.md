# Investigating a partial payment failure

The ledger commits before the order update times out. The provider retries
the same transaction. Both implementations eventually show a paid order.
Only one preserves the single-credit invariant.

From the repository root, use a new checkpoint path:

```bash
python3 -m src.payment_investigation rev-a --fault --checkpoint policy.json --pause
python3 -m src.payment_investigation rev-a --fault --checkpoint policy.json
python3 -m src.payment_investigation rev-b
```

The first command pauses (exit 3). The second resumes using the saved policy
and finds two credits and a reconciliation mismatch (exit 1). The third
uses a fresh revision and verifies one credit (exit 0). Missing evidence,
timeouts or an exhausted budget require human review (exit 2).

This is an isolated simulation with two ordered, read-only tools. The policy
determines whether the probe is needed. The checkpoint saves the policy only;
a later run can repeat the read-only probe. Use a trusted local checkpoint.
Revision labels are supplied by the caller. No PR code or live payments are
executed. Verification covers this scenario only, not release approval.
