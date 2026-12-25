"""Results files are untrusted: nothing in them is run, nothing exhausts the reader, and an error names the field."""
import re

import pytest

from piarun.contracts import Limits, SchemaError, from_schema_1, read_javascript, read_sqlite
from tests.contract.mapping import report, strict, there_and_back


FINDING = 'services.s3.findings.evidence'
SUMMARY = f'{FINDING}.evaluation_summary'


def put(payload, path, value):
    node = payload
    for part in path[:-1]:
        node = node[part]
    node[path[-1]] = value
    return payload


def finding_field(*path):
    return ('services', 's3', 'findings', 'evidence', *path)


@pytest.mark.parametrize('path, value, field', [
    (('services',), [], 'results.services'), (('account_id',), 7, 'results.account_id'),
    (('partition',), 7, 'results.partition'), (('provider_code',), '', 'results.provider_code'),
    (('service_list',), ['s3', None], 'results.service_list[1]'), (('last_run',), 'x', 'results.last_run'),
    (('last_run', 'time'), 5, 'last_run.time'), (('collection_status', 'complete'), 1, 'collection_status.complete'),
    (('collection_status', 'issues'), [7], 'collection_status.issues[0]'),
    (('collection_status', 'issues', 0, 'reason_code'), '', 'collection_status.issues[0].reason_code'),
    (('collection_status', 'issues', 0, 'region'), 5, 'collection_status.issues[0].region'),
    (('services', ''), {}, 'services'),
    (('services', 's3'), 'x', 'services.s3'), (('services', 's3', 'findings'), [], 'services.s3.findings'),
    (('services', 's3', 'findings', 'evidence'), None, FINDING), (finding_field('level'), 'low', f'{FINDING}.level'),
    (finding_field('items'), 'x', f'{FINDING}.items'), (finding_field('items'), [{}], f'{FINDING}.items[0]'),
    (finding_field('items'), ['iam.users.x'], f'{FINDING}.items[0]'),
    (finding_field('items'), ['s3x'], f'{FINDING}.items[0]'), (finding_field('flagged_items'), 0, f'{FINDING}.flagged_items'),
    (finding_field('flagged_items'), True, f'{FINDING}.flagged_items'),
    (finding_field('checked_items'), -1, f'{FINDING}.checked_items'),
    (finding_field('item_keys'), ['', ''], f'{FINDING}.item_keys'),
    (finding_field('assessment_status'), 'passed', f'{FINDING}.assessment_status'),
    (finding_field('references'), ['a', 1], f'{FINDING}.references[1]'), (finding_field('evaluation_summary'), [], SUMMARY),
    (finding_field('undetermined_items'), {'a': 1}, f'{FINDING}.undetermined_items'),
    (finding_field('evaluation_summary', 'counts', 'secure'), '1', f'{SUMMARY}.counts.secure'),
    (finding_field('evaluation_summary', 'observations', 1, 'outcome'), 'fine', f'{SUMMARY}.observations[1].outcome'),
    (finding_field('evaluation_summary', 'observations', 0, 'observed_attributes'), 'x',
     f'{SUMMARY}.observations[0].observed_attributes')])
def test_a_wrong_value_is_an_error_that_names_the_field(path, value, field):
    with pytest.raises(SchemaError) as problem:
        from_schema_1(put(report(), path, value))
    assert problem.value.field == field


@pytest.mark.parametrize('path', [
    (name,) for name in report() if name not in ('partition', 'services_from_earlier_run')] + [
        ('last_run', 'summary'), ('collection_status', 'issues'), finding_field('description')])
def test_a_missing_field_is_an_error(path):
    payload = node = report()
    for part in path[:-1]:
        node = node[part]
    del node[path[-1]]
    with pytest.raises(SchemaError, match=re.escape(path[-1]) + ': is missing'):
        from_schema_1(payload)


def nested(levels):
    value = 'end'
    for _ in range(levels):
        value = {'a': value}
    return value


def test_the_limit_of_levels():
    payload = put(report(), ('metadata',), nested(9))
    assert strict(there_and_back(payload)) == strict(payload)
    limits = Limits(depth=9)
    with pytest.raises(SchemaError, match='more than 9 levels'):
        from_schema_1(payload, limits)
    with pytest.raises(SchemaError, match='more than 100 levels'):
        from_schema_1(put(report(), ('metadata',), nested(50_000)))


HEAD = 'scoutsuite_results =\n'


@pytest.mark.parametrize('content, problem', [
    (b'', 'first line'), (b'{}', 'first line'), (b'exceptions =\n{}', 'first line'),
    (b'scoutsuite_results = alert(1);\n{}', 'first line'), (b'\xff\xfe\x00', 'not UTF-8'), (HEAD, 'not JSON'),
    (HEAD + '{};alert(1)', 'not JSON'), (HEAD + '(function(){})()', 'not JSON'), (HEAD + '[]', 'expected dict'),
    (HEAD + '{"a": NaN}', 'not JSON'), (HEAD + '{"a": 1e999}', 'too large'),
    (HEAD + '{"a": ' + '9' * 5000 + '}', 'digits'),
    (HEAD + '{"a": 1, "a": 2}', 'twice'), (HEAD + '[' * 200_000, 'levels'),
    (HEAD + '{"a":' * 101 + '1' + '}' * 101, 'levels')],
    ids=lambda value: str(value)[:40])  # Pytest puts the name into an environment variable, which Windows limits.
def test_a_file_that_is_no_results_file(tmp_path, content, problem):
    path = tmp_path / 'results.js'
    path.write_bytes(content.encode() if isinstance(content, str) else content)
    with pytest.raises(SchemaError, match=problem):
        read_javascript(path)


@pytest.mark.parametrize('read', [read_javascript, read_sqlite])
def test_size_and_absence(tmp_path, read):
    path = tmp_path / 'results'
    with pytest.raises(FileNotFoundError):
        read(path)
    path.write_bytes(b'x' * 11)
    with pytest.raises(SchemaError, match='larger than 10 bytes'):
        read(path, Limits(size=10))


def test_a_message_shows_no_control_characters_and_no_value():
    name = 'rule\x1b[2J\n' + 'x' * 500
    payload = put(report(), ('services', 's3', 'findings', name), {'description': 'sensitive'})
    with pytest.raises(SchemaError) as problem:
        from_schema_1(payload)
    assert '\x1b' not in str(problem.value) and '\n' not in str(problem.value) and len(str(problem.value)) < 300
    with pytest.raises(SchemaError) as problem:
        from_schema_1(put(report(), ('account_id',), {'password': 'sensitive'}))
    assert 'sensitive' not in str(problem.value)
