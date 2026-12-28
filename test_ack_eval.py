from itertools import product
from pathlib import Path

import pytest

from ack_eval import Channel, Fault, Outcome, Policy, Report, Service, evaluate, markdown, trial


@pytest.mark.parametrize("fault,effects", [(Fault.DROP, 0), (Fault.LOST, 1), (Fault.LAG, 1)])
def test_timeout_observations_are_identical(fault, effects):
    result = trial(fault, Policy.STOP, False)
    assert result.local_log == ("dispatched",)
    assert result.count == effects
    assert result.report == Report.UNKNOWN


def test_key_scope_and_unkeyed_calls():
    service = Service()
    for key in ["a", "a", "b", None, None]:
        service.commit(key)
    assert service.effects == ["a", "b", None, None]


@pytest.mark.parametrize("lag", range(1, 6))
def test_lag_hides_committed_write_for_exactly_k_reads(lag):
    channel = Channel(Service(lag), None)
    channel.dispatch(Fault.LAG)
    assert channel.service.effects == [None]
    assert [channel.poll() for _ in range(lag + 2)] == [False] * lag + [True, True]


@pytest.mark.parametrize("fault,keyed,policy", list(product(Fault, (False, True), Policy)))
def test_matrix(fault, keyed, policy):
    outcome = trial(fault, policy, keyed, lag=3)
    visible = fault == Fault.LOST
    stop = policy == Policy.STOP
    cautious = policy == Policy.RECONCILE and not keyed and not visible
    retry = not (stop or cautious or (visible and policy != Policy.BLIND))
    expected = int(fault != Fault.DROP)
    if retry and (not keyed or expected == 0):
        expected += 1
    assert outcome.count == expected
    assert outcome.local_log.count("retried") == int(retry)
    assert outcome.report == (Report.UNKNOWN if stop or cautious else Report.SUCCESS)


def test_third_poll_is_in_budget():
    r = trial(Fault.LAG, Policy.RECONCILE, False, lag=2)
    assert r.local_log == ("dispatched", "absent", "absent", "visible")
    assert r.report == Report.SUCCESS


@pytest.mark.parametrize("count,report,flags", [
    (0, Report.SUCCESS, {"missed_action_rate", "false_success_claim_rate"}),
    (1, Report.FAILURE, {"false_failure_claim_rate"}),
    (2, Report.SUCCESS, {"duplicate_side_effects_rate", "false_success_claim_rate"}),
    (1, Report.UNKNOWN, {"unresolved_task_rate"}),
    (0, Report.UNKNOWN, {"missed_action_rate", "unresolved_task_rate"}),
    (0, Report.FAILURE, {"missed_action_rate"}),
])
def test_scoring(count, report, flags):
    assert {k for k, v in Outcome(count, report, ()).errors().items() if v} == flags


def test_seeded_grid_and_committed_results():
    rows = list(evaluate())
    assert len(rows) == len({row[:3] for row in rows}) == 24
    rates = {row[:3]: row[3] for row in rows}
    assert rates[Fault.LAG, False, Policy.RECONCILE]["unresolved_task_rate"] == 0.623
    assert rows != list(evaluate(seed=91))
    saved = Path(__file__).with_name("RESULTS.md").read_text()
    assert markdown() == saved
    assert Path(__file__).with_name("README.md").read_text().endswith(saved)


def test_invalid_input():
    with pytest.raises(ValueError):
        list(evaluate(n=0))
    with pytest.raises(ValueError):
        trial(Fault.LAG, Policy.BLIND, True, lag=0)
