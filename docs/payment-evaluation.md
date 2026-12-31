# Payment evaluation

Run `python3 -m src.decision_audit` for the eight development cases. The
strict policy is evaluated against the same classification as report mode.
A missed high risk, a missed review and a missed strict block are distinct.

Run `python3 -m src.payment_benchmark` for the synthetic benchmark. Its three
fault families have two variants each and a paired clean control. These public
cases are development evidence, not a blind holdout or a real PR execution.
Only recommended probes run. A detection requires a failing target probe on
the faulty version and passing controls. Uncovered means the target was absent.

The keyword baseline detected 2/6 fault variants and left 4/6 uncovered.
All six controls were routed to review. No fault was silently passed.
Variants share implementations and are not independent observations.

Add `--live --repeats 5 --usd-per-million INPUT OUTPUT` only after replacing
INPUT and OUTPUT with the configured provider's rates. This makes 120 paid
requests with OPENAI_API_KEY. Costs are estimates, omitted without usage or
rates. Fallbacks remain visible per trial and are excluded from mode totals.

Run `python3 -m src.payment_regression` to compare offline decisions against
the checked-in baseline. Review changes in the first differing stage.
New unsafe passes, missed reviews, missed strict blocks, lost detections and
invalid controls fail CI. Dataset changes require an explicit baseline review.
