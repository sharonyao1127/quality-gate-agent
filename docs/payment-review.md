# Payment review

Run `python3 -m src.main --github-repository owner/repo --github-pr 3 --verify-payment-demo`.
The generated comment records the head SHA and simulated checks. The simulator
does not execute the PR. Run the command again after a new commit to refresh
the analysis. Add `--publish-comment` to publish using GITHUB_TOKEN.

To include local feedback, add `--review-file review.json` with this format,
replacing the example SHA with the reviewed commit:

```json
{"pr":"owner/repo#3","head":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","verdict":"missed_risk"}
```

Allowed verdicts are confirmed, missed_risk and false_positive. Feedback is
self-reported and does not authorize a merge. A changed head requires a new review.
Only the verdict is rendered. For evaluation, manually curate a sanitized
correction following the examples in eval_dataset/human_corrections.
