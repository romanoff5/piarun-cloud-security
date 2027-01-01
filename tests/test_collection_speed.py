"""Collection keeps its limit of requests at the same time, and does not become much slower. See docs/pci/PCI-02/BUDGETS.md."""
from concurrent.futures import ThreadPoolExecutor
import sys

from tests.collection import record, speed
from tests.contract.aws_account import SyntheticAccount


def test_collection_is_within_its_budget():
    expected = sum(record.recorded(record.TOGETHER)['requests'].values())
    runs = speed.measure_again_if_slow()
    for measured in runs:
        assert measured['requests'] == expected
        assert 1 < measured['most at once'] <= speed.AT_ONCE
    assert 0 < runs[-1]['seconds'] < speed.SECONDS, runs


def test_only_a_collector_that_is_always_slow_is_over_the_limit():
    def seconds_of(*times):
        runs = iter([{'seconds': seconds} for seconds in times])
        return [run['seconds'] for run in speed.measure_again_if_slow(lambda: next(runs))]
    assert seconds_of(9.0, 1.0) == [9.0]
    assert seconds_of(25.77, 9.0, 1.0) == [25.77, 9.0]
    assert seconds_of(25, 26, 27, 1.0) == [25, 26, 27]


def test_no_request_is_lost_if_many_threads_ask():
    """Without a lock some were, mostly the first ones for an operation. A scan with all its requests looked as if it had sent fewer."""
    account, before = SyntheticAccount(), sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        with ThreadPoolExecutor(8) as threads:
            list(threads.map(lambda _: [account._requested(name) for name in range(20_000)], range(8)))
    finally:
        sys.setswitchinterval(before)
    assert set(account.requests.values()) == {8}
