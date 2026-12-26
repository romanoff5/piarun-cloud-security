"""Collection of AWS delivers what it delivered before PCI-05, for accounts that have every field the SDK knows.

tests/collection/record.py says what a record is, and how to write a new one if a change is intended.
"""
import pytest

from tests.collection import record


@pytest.mark.parametrize('service', record.SERVICES)
def test_collection_is_as_recorded(service):
    assert list(record.differences(record.recorded(service), record.record(service))) == []


def test_joined_services_are_as_recorded():
    assert list(record.differences(record.recorded(record.TOGETHER), record.together())) == []


def test_every_service_has_a_record():
    assert {path.stem for path in record.RECORDS.glob('*.json')} == {*record.SERVICES, record.TOGETHER}


@pytest.mark.parametrize('service', record.SERVICES)
def test_a_record_has_resources_and_a_gap_for_a_refusal(service):
    """An empty record would agree with a collector that finds nothing."""
    values = record.recorded(service)
    assert len(record.text_of(values['resources'])) > 400
    assert all(refused['exit_code'] for refused in values['refused'].values() if refused['gaps'] == []), service
