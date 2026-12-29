"""Collection keeps its limit of requests at the same time, and does not become much slower. See docs/pci/PCI-02/BUDGETS.md."""
from concurrent.futures import ThreadPoolExecutor
import sys

from tests.collection import record, speed
from tests.contract.aws_account import SyntheticAccount


def test_collection_is_within_its_budget():
    measured = speed.measure()
    assert measured['requests'] == sum(record.recorded(record.TOGETHER)['requests'].values())
    assert 1 < measured['most at once'] <= speed.AT_ONCE
    assert 0 < measured['seconds'] < speed.SECONDS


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
