"""Verify the isolated KSPM evidence candidate through the shared data-only codecs."""

from dataclasses import replace
from html import escape
from html.parser import HTMLParser

import pytest

from piarun.contracts import from_schema_1, read_javascript, read_sqlite, to_schema_1, write_javascript, write_sqlite
from piarun.contracts import SchemaError, schema_1
from piarun.contracts.findings import read_finding
from piarun.contracts.json_text import dump, thaw
from piarun.engine.evaluation import AssessmentEngine
from piarun.model import CheckedItem, Evidence, FindingStatus, Outcome, Results
from tests.pci_10a_schema1_candidate import FIELD, read_candidate, write_candidate_v1 as write_candidate
from tests.test_pci_10a_engine_identities import _assess, _two_containers, _USER
from tests.test_pci_10a_engine_integration import RULES, RUN
from tests.test_pci_10a_workloads import ACCOUNT, pod, subject


_HOSTILE = '<img src="https://external.invalid/pixel" onerror="x"> & </script>'
_EVIDENCE = Evidence({'observed': _HOSTILE}, 'synthetic evidence')
_CASES = (
    pytest.param(('findings.js', write_javascript, read_javascript), id='json-in-javascript'),
    pytest.param(('findings.sqlite', write_sqlite, read_sqlite), id='sqlite'),
)


@pytest.fixture
def candidate(monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(schema_1, 'write_finding', write_candidate)
        patch.setattr(schema_1, 'read_finding', read_candidate)
        yield


@pytest.fixture
def result_set():
    pending = subject(pod(os='unrecognized', containers=[{'name': 'helper'}, {'name': 'sidecar'}]), name='uncertain.app')
    win = subject(pod(os='windows'), name='excluded.app')
    secure = subject(pod({'runAsNonRoot': True, 'runAsUser': 101}), name='observed.app')
    result, inventory = _assess(_USER, _two_containers(), pending, win, secure)
    items = tuple(replace(check, evidence=_EVIDENCE) if check.key == 'helper' else check for check in result.items)
    chosen = next(check for check in items if check.outcome is Outcome.INSECURE and check.key == 'app')
    findings = (replace(result, items=tuple(check for check in items if check is not chosen), excepted=(chosen,)),)
    return Results(ACCOUNT, RUN, ('workloads',), inventory, findings)


def _named_items(finding):
    return [(item.resource, item.setting, item.key, item.outcome, item.evidence.source, thaw(item.evidence.values))
            for item in finding.items + finding.excepted]


def _record(payload):
    return payload['services']['workloads']['findings'][_USER]


@pytest.mark.parametrize('codec', _CASES)
def test_candidate_round_trip_preserves_counts_keys_and_observed_attributes(candidate, result_set, tmp_path, codec):
    file, write, read = codec
    path = tmp_path / file
    before, = result_set.findings
    write(path, result_set)
    reopened = read(path)
    after, = reopened.results.findings
    assert before.numbers == after.numbers == (6, 1, 1, 2, 1, 1)
    assert after.status is FindingStatus.FLAGGED and after.lacks_data
    assert _named_items(after) == _named_items(before)
    assert reopened.results.account == result_set.account and not reopened.results.is_complete
    write(path, reopened.results, reopened.carried)
    assert _named_items(read(path).results.findings[0]) == _named_items(before)


def test_schema_one_unchanged_reader_fails_closed_on_candidate_projection(result_set, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(schema_1, 'write_finding', write_candidate)
        payload = to_schema_1(result_set)
    before, = result_set.findings
    fallback, = from_schema_1(payload).results.findings
    assert fallback.numbers == before.numbers
    assert fallback.status is FindingStatus.FLAGGED and not fallback.flagged[0].evidence
    assert fallback.lacks_data


def test_candidate_rejects_older_kspm_report_when_lost_unknowns_cannot_be_recovered(result_set, monkeypatch):
    payload = to_schema_1(result_set)
    assert from_schema_1(payload).results.findings[0].numbers.unknown == 1
    monkeypatch.setattr(schema_1, 'read_finding', read_candidate)
    with pytest.raises(SchemaError, match='unrecoverable outcomes'):
        from_schema_1(payload)


def test_legacy_object_report_keeps_shared_fields_and_original_behavior(candidate, result_set):
    legacy = replace(result_set.findings[0], rule_id='historical-rule')
    payload = to_schema_1(replace(result_set, findings=(legacy,)))
    report = payload['services']['workloads']['findings']['historical-rule']
    assert FIELD not in report['evaluation_summary']
    restored, = from_schema_1(payload).results.findings
    assert restored.rule_id == legacy.rule_id
    assert restored.numbers.flagged == 1 and restored.numbers.excepted == 1


@pytest.mark.parametrize('bad', ('count', 'resource', 'outcome', 'key', 'excepted', 'missing', 'null'))
def test_invalid_candidate_rows_fail_closed(candidate, result_set, bad):
    payload = to_schema_1(result_set)
    rows = _record(payload)['evaluation_summary'][FIELD]['items']
    flagged = next(row for row in rows if row['outcome'] == 'insecure' and not row['excepted'])
    if bad == 'count':
        rows.pop()
    elif bad == 'missing':
        flagged.pop('key')
    else:
        key, value = {
            'resource': ('subject', 'identity.absent'),
            'outcome': ('outcome', 'unexpected'),
            'key': ('key', 'another-container'),
            'excepted': ('excepted', 'false'),
            'null': ('evidence', {'source': '', 'values': {}}),
        }[bad]
        flagged[key] = value
    with pytest.raises(SchemaError, match=FIELD):
        from_schema_1(payload)


def test_duplicate_member_identity_is_rejected(candidate, result_set):
    payload = to_schema_1(result_set)
    rows = _record(payload)['evaluation_summary'][FIELD]['items']
    first, second = [row for row in rows if row['outcome'] == 'unknown']
    second['key'] = first['key']
    with pytest.raises(SchemaError, match='duplicate item identity'):
        from_schema_1(payload)


def test_unknown_item_cannot_move_to_another_observed_subject(candidate, result_set):
    payload = to_schema_1(result_set)
    rows = _record(payload)['evaluation_summary'][FIELD]['items']
    unknown = next(row for row in rows if row['outcome'] == 'unknown')
    secure = next(row for row in rows if row['outcome'] == 'secure')
    unknown['subject'] = secure['subject']
    with pytest.raises(SchemaError, match='unknown item paths disagree'):
        from_schema_1(payload)


def test_unknown_at_resource_root_does_not_replace_a_flag_observation(candidate, result_set, monkeypatch):
    original, = result_set.findings
    flagged = original.flagged[0]
    unknown = CheckedItem(flagged.resource, Outcome.UNKNOWN, _EVIDENCE)
    finding = replace(original, items=(flagged, unknown), excepted=())
    payload = to_schema_1(replace(result_set, findings=(finding,)))
    restored, = from_schema_1(payload).results.findings
    assert _named_items(restored) == _named_items(finding)
    with monkeypatch.context() as patch:
        patch.setattr(schema_1, 'read_finding', read_finding)
        fallback, = from_schema_1(payload).results.findings
    assert fallback.numbers == finding.numbers
    assert fallback.flagged[0].evidence == flagged.evidence


def test_untrusted_text_stays_data_through_codec_and_escaped_output(candidate, result_set, tmp_path):
    path = tmp_path / 'findings.js'
    write_javascript(path, result_set)
    reopened = read_javascript(path)
    value = next(check.evidence.values['observed'] for check in reopened.results.findings[0].items if check.key == 'helper')
    assert value == _HOSTILE
    tags = []
    parser = HTMLParser()
    parser.handle_starttag = lambda tag, attrs: tags.append((tag, attrs))
    parser.feed(f'<pre>{escape(value)}</pre>')
    assert tags == [('pre', [])]
    path.write_text(f'scoutsuite_results =\n{dump(to_schema_1(result_set))}\nalert(1)', encoding='ascii')
    with pytest.raises(SchemaError, match='not JSON'):
        read_javascript(path)


def test_service_level_observation_uses_existing_identity_contract(candidate, result_set):
    rule, = (rule for rule in RULES if rule.id == 'KSPM-CL-01')
    finding, = AssessmentEngine().evaluate(ACCOUNT, result_set.inventory, [rule])
    assert isinstance(finding.items[0], CheckedItem)
    payload = to_schema_1(replace(result_set, findings=(finding,)))
    restored, = from_schema_1(payload).results.findings
    assert restored.numbers == finding.numbers
    assert restored.items[0].resource == finding.items[0].resource
