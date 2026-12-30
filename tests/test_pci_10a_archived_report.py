"""Historical Kubernetes fixtures derived from the independent external contract."""

import copy
import sqlite3

import pytest

from piarun.contracts import SchemaError
from piarun.contracts.json_text import dump
from tests.pci_10a_archive_candidate import read_archive, read_archived_exceptions


_RULE = 'pod-host-pid-true'
_ITEM = 'pod.namespaces.example.pods.sample.app.spec.hostPID'
_ARCHIVE = {
    'provider_code': 'kubernetes', 'account_id': 'synthetic-legacy', 'service_list': ['pod'],
    'services': {'pod': {'findings': {_RULE: {
        'description': 'Synthetic archived finding', 'level': 'warning', 'checked_items': 2,
        'flagged_items': 1, 'items': [_ITEM], 'item_keys': ['k1:synthetic'],
    }}, 'optional_field': '<script>synthetic archived value</script>'}},
}


def _save(path, value):
    if path.suffix == '.sqlite':
        connection = sqlite3.connect(path)
        try:
            connection.execute('CREATE TABLE unnamed (key TEXT PRIMARY KEY, value BLOB)')
            connection.executemany('INSERT INTO unnamed VALUES (?, ?)', ((name, dump(data)) for name, data in value.items()))
            connection.commit()
        finally:
            connection.close()
    else:
        prefix = 'scoutsuite_results =\n' if path.suffix == '.js' else ''
        path.write_text(prefix + dump(value), encoding='ascii')


@pytest.mark.parametrize('name', ('result.js', 'result.json', 'result.sqlite'))
@pytest.mark.parametrize('schema', (0, 1))
def test_archived_envelope_preserves_flags_evidence_and_bytes(tmp_path, name, schema):
    path = tmp_path / name
    expected = copy.deepcopy(_ARCHIVE)
    if schema:
        expected['report_schema_version'] = schema
    _save(path, expected)
    before = path.read_bytes()
    result = read_archive(path)
    assert result == expected and path.read_bytes() == before
    assert result['services']['pod']['findings'][_RULE]['items'] == [_ITEM]
    assert 'collection_status' not in result and (schema != 0) == ('report_schema_version' in result)


def test_archived_exception_strings_stay_in_their_original_scope(tmp_path):
    path = tmp_path / 'archived-exceptions.js'
    exceptions = {'pod': {_RULE: [_ITEM, f'{_ITEM} k1:synthetic']}}
    original = ('exceptions =\n' + dump(exceptions)).encode('ascii')
    path.write_bytes(original)
    assert read_archived_exceptions(path) == exceptions and path.read_bytes() == original


@pytest.mark.parametrize('payload', (
    'scoutsuite_results =\n{}\nalert(1)',
    'scoutsuite_results =\n{"services":{},"report_schema_version":2}',
    'scoutsuite_results =\n{"services":{},"report_schema_version":null}',
))
def test_archived_reader_rejects_executable_or_unsupported_envelopes(tmp_path, payload):
    path = tmp_path / 'result.js'
    path.write_text(payload, encoding='ascii')
    with pytest.raises(SchemaError):
        read_archive(path)
