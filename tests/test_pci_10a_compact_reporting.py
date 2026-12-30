"""Lossless and deterministic version 2 candidate reports."""

from copy import deepcopy
from dataclasses import replace

import pytest

from piarun.contracts import from_schema_1, read_javascript, read_sqlite, schema_1, to_schema_1, write_javascript, write_sqlite
from piarun.contracts.checks import SchemaError
from piarun.contracts.json_text import dump
from piarun.engine import path_of
from piarun.model import CheckedItem, Outcome
from tests.pci_10a_compact_candidate import FIELD
from tests.pci_10a_member_candidate import accept_modern, member_exception_key
from tests.pci_10a_schema1_candidate import read_candidate, write_candidate, write_candidate_v1
from tests.test_pci_10a_reporting import _HOSTILE, _named_items, _record, result_set


@pytest.fixture
def compact(monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(schema_1, 'write_finding', write_candidate)
        patch.setattr(schema_1, 'read_finding', read_candidate)
        yield


@pytest.mark.parametrize('codec', (
    ('report.js', write_javascript, read_javascript), ('report.sqlite', write_sqlite, read_sqlite),
))
def test_compact_round_trip_restores_all_items_including_hostile_text(result_set, compact, codec, tmp_path):
    name, write, read = codec
    original, = result_set.findings
    flagged, = original.flagged
    unnamed = CheckedItem(flagged.resource, Outcome.INSECURE, flagged.evidence)
    initial = replace(original, items=(*original.items, unnamed))
    uid = unnamed.evidence.values['uid']
    key = member_exception_key(initial.rule_id, unnamed, uid)
    approval = {initial.service: {initial.rule_id: [f'{path_of(unnamed)} {key}']}}
    finding = accept_modern(initial, approval, result_set.inventory)
    assert unnamed in finding.excepted
    target = tmp_path / name
    write(target, replace(result_set, findings=(finding,)))
    restored, = read(target).results.findings
    assert _named_items(restored) == _named_items(finding)
    assert restored.numbers == finding.numbers and restored.status is finding.status
    assert any(item.evidence.values.get('observed') == _HOSTILE for item in restored.items)
    saved_unnamed, = (item for item in restored.excepted if not item.key)
    assert member_exception_key(finding.rule_id, saved_unnamed, uid) == key


def test_unchanged_schema_one_reader_can_read_status_counts_and_paths(result_set, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(schema_1, 'write_finding', write_candidate)
        payload = to_schema_1(result_set)
    expected, = result_set.findings
    observed, = from_schema_1(payload).results.findings
    assert observed.numbers == expected.numbers and observed.status is expected.status
    assert tuple(map(path_of, observed.flagged)) == tuple(map(path_of, expected.flagged))
    assert 'observations' not in _record(payload)['evaluation_summary']


def test_tables_are_deduplicated_and_order_is_deterministic(result_set):
    finding, = result_set.findings
    reordered = replace(finding, items=tuple(reversed(finding.items)))
    payload = write_candidate(finding)
    assert dump(write_candidate(finding)) == dump(write_candidate(reordered)) == dump(payload)
    detail = payload['evaluation_summary'][FIELD]
    assert len(detail['items']) == len(finding.items) + len(finding.excepted)
    assert len(detail['subjects']) == len({item.resource for item in finding.items + finding.excepted})
    assert len(detail['evidence']) == len({dump(row) for row in detail['evidence']})


@pytest.mark.parametrize(('defect', 'message'), (
    ('unknown_subject', 'unknown subject reference'), ('unknown_evidence', 'unknown evidence reference'),
    ('negative_ref', 'unknown subject reference'), ('boolean_ref', 'unknown subject reference'),
    ('duplicate_subject', 'duplicate subject entry'), ('duplicate_evidence', 'duplicate evidence entry'),
    ('unused_subject', 'unused subject or evidence entry'), ('unused_evidence', 'unused subject or evidence entry'),
    ('schema_counts', 'schema 1 summary counts'), ('row_counts', 'schema 1 counts'),
    ('bad_context', 'invalid evidence context reference'), ('ambiguous_version', 'conflicting report candidate versions'),
))
def test_compact_candidate_rejects_malformed_or_conflicting_tables(result_set, compact, defect, message):
    payload = to_schema_1(result_set)
    summary = _record(payload)['evaluation_summary']
    tamper(summary, defect)
    with pytest.raises(SchemaError, match=message):
        from_schema_1(payload)


def tamper(summary, defect):
    tables = summary[FIELD]
    rows, subjects, evidence = (tables[key] for key in ('items', 'subjects', 'evidence'))
    if defect == 'unused_subject':
        subjects.append(['workloads', False, {}])
    elif defect == 'unused_evidence':
        evidence.append(['synthetic extra', {}, 0])
    elif defect in ('duplicate_subject', 'duplicate_evidence'):
        table = subjects if defect == 'duplicate_subject' else evidence
        table.append(deepcopy(table[0]))
    elif defect in ('unknown_subject', 'unknown_evidence', 'negative_ref', 'boolean_ref'):
        values = {'unknown_subject': (0, len(subjects)), 'unknown_evidence': (4, len(evidence)),
                  'negative_ref': (0, -1), 'boolean_ref': (0, False)}
        column, value = values[defect]
        rows[0][column] = value
    else:
        _tamper_counts_or_context(defect, summary, rows, evidence)


def _tamper_counts_or_context(defect, summary, items, evidence):
    if defect == 'schema_counts':
        summary['counts']['insecure'] += 1
    elif defect == 'row_counts':
        flagged = next(row for row in items if row[3] == 1)
        flagged[3] = 3
    elif defect == 'bad_context':
        observed = next(row for row in evidence if row[2])
        observed[1]['uid'] = 'another-uid'
    else:
        summary['kspm_items_v1'] = {}


def test_compact_reader_retains_v1_candidate_compatibility(result_set, monkeypatch):
    monkeypatch.setattr(schema_1, 'write_finding', write_candidate_v1)
    monkeypatch.setattr(schema_1, 'read_finding', read_candidate)
    payload = to_schema_1(result_set)
    assert 'kspm_items_v1' in _record(payload)['evaluation_summary']
    before, = result_set.findings
    after, = from_schema_1(payload).results.findings
    assert _named_items(before) == _named_items(after) and before.numbers == after.numbers
