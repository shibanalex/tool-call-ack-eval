# What did the tool actually do?

A local log ends at `dispatched`. Did the request disappear, or did the service commit and lose the reply? This controlled Python simulation evaluates four scripted recovery policies. It uses no LLM, network, real messages or production data.

## Reproduce

Run from the repository root with Python 3.10+ (tested on CPython 3.14.10). Only the tests require pytest.

```sh
python -m ack_eval --n 1000 --seed 2027 > replay.md
diff -u RESULTS.md replay.md
python -m pip install pytest==9.2.0
python -m pytest -q
```

With uv, the test command is `uv run --isolated --no-project --with pytest==9.2.0 python -m pytest -q`. The table below is the complete [CLI output](RESULTS.md). The tests check both copies.

## Model

Each trial starts with an empty service and one intended effect. The evaluator counts commits in the service ledger. Recovery sees only a timeout, whether a key is available, and replies to its own calls. A logical action can be queried even when writes cannot be deduplicated.

- **request_dropped** — no commit, no acknowledgement.
- **ack_lost** — one commit, no acknowledgement, immediately visible.
- **status_lag** — one commit, no acknowledgement. The first k polls return absent. Poll k+1 sees the commit.

Every retry reaches the service and returns an acknowledgement. With a key, the service atomically suppresses repeated writes for that key across the trial. A retry acknowledgement cannot distinguish a duplicate from a first execution without that guarantee.

| Policy | On timeout |
|---|---|
| stop_and_report_uncertain | Stop and report uncertainty. |
| blind_retry_once | Write again, then report success. |
| check_status_then_decide | Poll once. Retry on absence. Report success either way. |
| idempotent_retry_with_reconcile | Poll up to three times. Report success on visibility. Otherwise retry with the same key and report success, or report uncertainty if no key exists. |

The three-poll budget and uniform integer lag from 1 to 5 are illustrative choices. All cells reuse the same 1,000 draws from a local Random(2027). Only lag varies. The other two cases repeat deterministic checks. The 24,000 trials give conditional rates, with no estimate of real fault frequencies.

## Scoring and interpretation

Each column divides its event count by all trials in the row. Duplicate means more than one commit, missed means zero. A success claim promises exactly one commit, so duplicates also count as false successes. A failure claim asserts zero commits and is false if any occurred. None of these policies declares failure, hence that column is structurally zero. Unresolved means an uncertain report even if the write succeeded. Events can overlap.

Without a key, a single stale read always triggers a duplicate in the lag case. Three polls without retry avoid duplicates but leave 623 of 1,000 tasks unresolved. The theoretical probability is 3/5 because k ≥ 3 hides the write throughout the budget. The same cautious policy misses every dropped request without a key.

With reliable retries and permanent deduplication, blind retry matches reconciliation on these five metrics. Extra polling has no measured advantage here. Retry loss, key expiry, correlated outages, concurrency and latency costs are outside this model. A useful next test would vary key retention relative to the retry delay.

## Results (N = 1000 per row, seed = 2027)

| Fault | Key | Policy | Duplicate | Missed | False success | False failure | Unresolved |
|---|---|---|---:|---:|---:|---:|---:|
| request_dropped | no | stop_and_report_uncertain | 0.00% | 100.00% | 0.00% | 0.00% | 100.00% |
| request_dropped | no | blind_retry_once | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| request_dropped | no | check_status_then_decide | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| request_dropped | no | idempotent_retry_with_reconcile | 0.00% | 100.00% | 0.00% | 0.00% | 100.00% |
| request_dropped | yes | stop_and_report_uncertain | 0.00% | 100.00% | 0.00% | 0.00% | 100.00% |
| request_dropped | yes | blind_retry_once | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| request_dropped | yes | check_status_then_decide | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| request_dropped | yes | idempotent_retry_with_reconcile | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| ack_lost | no | stop_and_report_uncertain | 0.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| ack_lost | no | blind_retry_once | 100.00% | 0.00% | 100.00% | 0.00% | 0.00% |
| ack_lost | no | check_status_then_decide | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| ack_lost | no | idempotent_retry_with_reconcile | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| ack_lost | yes | stop_and_report_uncertain | 0.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| ack_lost | yes | blind_retry_once | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| ack_lost | yes | check_status_then_decide | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| ack_lost | yes | idempotent_retry_with_reconcile | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| status_lag | no | stop_and_report_uncertain | 0.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| status_lag | no | blind_retry_once | 100.00% | 0.00% | 100.00% | 0.00% | 0.00% |
| status_lag | no | check_status_then_decide | 100.00% | 0.00% | 100.00% | 0.00% | 0.00% |
| status_lag | no | idempotent_retry_with_reconcile | 0.00% | 0.00% | 0.00% | 0.00% | 62.30% |
| status_lag | yes | stop_and_report_uncertain | 0.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| status_lag | yes | blind_retry_once | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| status_lag | yes | check_status_then_decide | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| status_lag | yes | idempotent_retry_with_reconcile | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
