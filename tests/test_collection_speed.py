"""Collection keeps its limit of requests at the same time, and does not become much slower. See docs/pci/PCI-02/BUDGETS.md."""
from tests.collection import record, speed


def test_collection_is_within_its_budget():
    measured = speed.measure()
    assert measured['requests'] == sum(record.recorded(record.TOGETHER)['requests'].values())
    assert 1 < measured['most at once'] <= speed.AT_ONCE
    assert 0 < measured['seconds'] < speed.SECONDS
