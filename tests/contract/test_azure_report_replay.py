"""Rules over a saved Azure report, and exceptions: each entry accepts exactly one item or says why it accepts none."""
import copy
import dataclasses

import pytest

from piarun.contracts import SchemaError
from piarun.contracts.azure import read_tenant_report, to_payload, write_tenant_report
from piarun.engine import path_of
from piarun.model import FindingStatus
from piarun.rules.azure import rules
from piarun.scan.azure.exceptions import AMBIGUOUS, NO_ITEM, UNKNOWN_RULE, check_entries, with_exceptions
from piarun.scan.azure.replay import replay, replayed_report
from tests.contract.azure_report_cases import BROAD, HTTPS, assessed, finding, report_of


@pytest.fixture(scope='module')
def report():
    return report_of(assessed())


@pytest.mark.parametrize('suffix', ['.js', '.db'])
def test_a_replay_finds_the_same_in_the_same_evidence(tmp_path, report, suffix):
    path = tmp_path / f'results{suffix}'
    write_tenant_report(path, report)
    again = replayed_report(replay(read_tenant_report(path), 'later'))
    assert (again.results.findings, again.results.inventory) == (report.results.findings, report.results.inventory)
    assert (again.results.run.time, again.results.run.version) == (report.results.run.time, 'later')
    assert again.details == dataclasses.replace(report.details, replayed=True)
    write_tenant_report(path, again)
    assert replayed_report(replay(read_tenant_report(path), 'later')) == again


def test_a_replay_applies_the_present_rules(report):
    kept = tuple(rule for rule in rules() if rule.id == HTTPS)
    again = replayed_report(replay(to_payload(report), 'later', kept))
    assert [one.rule_id for one in again.results.findings] == [HTTPS]


def test_a_nested_object_stays_a_property(report):
    account = replay(to_payload(report), 'later').scopes[1].inventory.of_kind('storageaccounts', ('storage_account',))[0]
    connection, = account.properties['properties']['privateEndpointConnections']
    assert connection['properties']['privateEndpoint']['id'].endswith('/privateEndpoints/pe')


def _not_exact(payload):
    payload['azure_details']['replayable'] = False


def _without_details(payload):
    del payload['azure_details']


def _without_scope(payload):
    del payload['azure_details']['scopes'][1]


@pytest.mark.parametrize('damage', [_not_exact, _without_details, _without_scope])
def test_a_file_that_cannot_be_replayed_is_refused(report, damage):
    payload = copy.deepcopy(to_payload(report))
    damage(payload)
    with pytest.raises(SchemaError):
        replay(payload, 'later')


def test_an_exception_accepts_one_rule_of_a_group_and_no_other(report):
    chosen, *others = finding(report, BROAD).flagged
    found = with_exceptions(report, {'network': {BROAD: [path_of(chosen)]}})
    after = finding(found, BROAD)
    assert ([path_of(item) for item in after.excepted], after.flagged) == ([path_of(chosen)], tuple(others))
    assert [(one.item, one.reason) for one in found.details.exceptions] == [(path_of(chosen), '')]


def test_the_path_of_the_group_accepts_nothing(report):
    chosen = finding(report, BROAD).flagged[0]
    group = path_of(chosen).partition('.security_rule.')[0]
    found = with_exceptions(report, {'network': {BROAD: [group]}})
    assert finding(found, BROAD) == finding(report, BROAD)
    assert [one.reason for one in found.details.exceptions] == [NO_ITEM]


def test_another_spelling_of_an_arm_identifier_is_the_same_item(report):
    path = path_of(finding(report, HTTPS).flagged[0])
    found = with_exceptions(report, {'storageaccounts': {HTTPS: [path.upper()]}})
    assert [one.item for one in found.details.exceptions] == [path]


def test_every_accepted_item_is_not_secure(report):
    entries = {'storageaccounts': {HTTPS: [path_of(item) for item in finding(report, HTTPS).flagged]}}
    after = finding(with_exceptions(report, entries), HTTPS)
    assert (len(after.excepted), after.numbers.secure, after.status) == (2, 0, FindingStatus.INCOMPLETE)


@pytest.mark.parametrize(('answer', 'reason'), [(None, UNKNOWN_RULE), ((HTTPS, 'elsewhere'), NO_ITEM)])
def test_an_earlier_rule_needs_an_alias_that_leads_to_an_item(report, answer, reason):
    found = with_exceptions(report, {'storageaccounts': {'earlier': ['x']}}, lambda *_: answer)
    assert [(one.rule, one.entry, one.item, one.reason) for one in found.details.exceptions] == [('earlier', 'x', '', reason)]
    assert found.results == report.results


def test_an_entry_that_fits_two_items_accepts_none(report):
    first = finding(report, HTTPS).flagged[0]
    twin = dataclasses.replace(first, resource=dataclasses.replace(first.resource, id=first.resource.id.upper()))
    doubled = dataclasses.replace(finding(report, HTTPS), items=(first, twin))
    findings = tuple(doubled if one.rule_id == HTTPS else one for one in report.results.findings)
    unclear = dataclasses.replace(report, results=dataclasses.replace(report.results, findings=findings))
    found = with_exceptions(unclear, {'storageaccounts': {HTTPS: [path_of(first)]}})
    assert [one.reason for one in found.details.exceptions] == [AMBIGUOUS]
    assert not finding(found, HTTPS).excepted


@pytest.mark.parametrize('data', [[], {'network': []}, {'network': {'rule': 'path'}}, {'network': {'rule': [1]}}])
def test_an_exception_file_with_another_shape_is_refused(data):
    with pytest.raises(SchemaError, match='exceptions'):
        check_entries(data)
