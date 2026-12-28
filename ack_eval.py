"""One logical action per isolated service. Run with python -m ack_eval."""
import argparse
import random
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol


class Fault(str, Enum):
    DROP = "request_dropped"
    LOST = "ack_lost"
    LAG = "status_lag"


class Policy(str, Enum):
    STOP = "stop_and_report_uncertain"
    BLIND = "blind_retry_once"
    CHECK = "check_status_then_decide"
    RECONCILE = "idempotent_retry_with_reconcile"


class Report(Enum):
    SUCCESS = "executed exactly once"
    FAILURE = "no execution"
    UNKNOWN = "uncertain"


@dataclass
class Service:
    stale_polls: int = 0
    effects: list[str | None] = field(default_factory=list)

    def commit(self, key: str | None) -> None:
        if key is None or key not in self.effects:
            self.effects.append(key)

    def status(self) -> bool:
        # The read model tracks the logical action even without deduplication.
        if self.stale_polls > 0:
            self.stale_polls -= 1
            return False
        return bool(self.effects)


class RecoveryIO(Protocol):
    def poll(self) -> bool: ...
    def retry(self) -> None: ...


@dataclass
class Channel:
    service: Service
    key: str | None
    local_log: list[str] = field(default_factory=list)

    def dispatch(self, fault: Fault) -> None:
        self.local_log.append("dispatched")
        if fault != Fault.DROP:
            self.service.commit(self.key)
        # All three first attempts time out without an acknowledgement.

    def poll(self) -> bool:
        visible = self.service.status()
        self.local_log.append("visible" if visible else "absent")
        return visible

    def retry(self) -> None:
        self.local_log.append("retried")
        self.service.commit(self.key)
        self.local_log.append("ack")


def recover(io: RecoveryIO, policy: Policy, keyed: bool) -> Report:
    """The policy sees observations and key availability, never the fault."""
    if policy == Policy.STOP:
        return Report.UNKNOWN
    if policy == Policy.CHECK:
        if io.poll():
            return Report.SUCCESS
    elif policy == Policy.RECONCILE:
        for _ in range(3):
            if io.poll():
                return Report.SUCCESS
        if not keyed:
            return Report.UNKNOWN
    elif policy != Policy.BLIND:
        raise ValueError(policy)
    io.retry()
    return Report.SUCCESS


METRICS = (
    "duplicate_side_effects_rate",
    "missed_action_rate",
    "false_success_claim_rate",
    "false_failure_claim_rate",
    "unresolved_task_rate",
)


@dataclass(frozen=True)
class Outcome:
    count: int
    report: Report
    local_log: tuple[str, ...]

    def errors(self) -> dict[str, bool]:
        return {
            "duplicate_side_effects_rate": self.count > 1,
            "missed_action_rate": self.count == 0,
            "false_success_claim_rate": self.report == Report.SUCCESS and self.count != 1,
            "false_failure_claim_rate": self.report == Report.FAILURE and self.count > 0,
            "unresolved_task_rate": self.report == Report.UNKNOWN,
        }


def trial(fault: Fault, policy: Policy, keyed: bool, lag: int = 1) -> Outcome:
    if fault == Fault.LAG and lag < 1:
        raise ValueError("status_lag requires at least one stale poll")
    service = Service(lag if fault == Fault.LAG else 0)
    channel = Channel(service, "action-1" if keyed else None)
    channel.dispatch(fault)
    report = recover(channel, policy, keyed)
    return Outcome(len(service.effects), report, tuple(channel.local_log))


def evaluate(n: int = 1000, seed: int = 2027):
    if n < 1:
        raise ValueError("n must be positive")
    rng = random.Random(seed)
    lags = [rng.randint(1, 5) for _ in range(n)]
    for fault in Fault:
        for keyed in (False, True):
            for policy in Policy:
                totals = Counter()
                for lag in lags:
                    totals.update(trial(fault, policy, keyed, lag).errors())
                yield fault, keyed, policy, {m: totals[m] / n for m in METRICS}


def markdown(n: int = 1000, seed: int = 2027) -> str:
    lines = [
        f"## Results (N = {n} per row, seed = {seed})",
        "",
        "| Fault | Key | Policy | Duplicate | Missed | False success | False failure | Unresolved |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for fault, keyed, policy, rates in evaluate(n, seed):
        cells = [fault.value, "yes" if keyed else "no", policy.value]
        cells.extend(f"{rates[m]:.2%}" for m in METRICS)
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=2027)
    args = parser.parse_args()
    if args.n < 1:
        parser.error("--n must be positive")
    print(markdown(args.n, args.seed), end="")
