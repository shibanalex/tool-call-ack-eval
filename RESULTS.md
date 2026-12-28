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
