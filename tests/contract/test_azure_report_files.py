"""The files of an Azure report: one place for every item, complete evidence, and what other tools read from them."""
import copy

import pytest

from piarun.contracts import SchemaError, from_schema_1, to_schema_1
from piarun.contracts.azure import from_payload, read_tenant_report, to_payload, write_tenant_report
from piarun.engine import path_of
from piarun.model import FindingStatus, GapStatus, Outcome
from tests.contract.azure_bridge_harness import FIRST, SECOND, TENANT, Cloud
from tests.contract.azure_report_cases import (
    BROAD, HTTPS, REFUSED, SECRET, STORAGE, assessed, finding, report_of, storage)
from tests.contract.schema import schema_problems


@pytest.fixture(scope='module')
def assessment():
    return assessed()


@pytest.fixture(scope='module')
def report(assessment):
    return report_of(assessment)


def written(folder, report, suffix):
    path = folder / f'results{suffix}'
    write_tenant_report(path, report)
    return path


def test_the_tenant_is_the_account_and_every_path_names_its_subscription(report):
    payload = to_payload(report)
    assert schema_problems(payload) == []
    assert (payload['provider_code'], payload['account_id'], payload['report_schema_version']) == ('azure', TENANT, 1)
    paths = [path_of(item) for item in finding(report, HTTPS).flagged]
    assert [path.split('.')[:5] for path in paths] == [
        ['storageaccounts', 'regions', 'westeurope', 'subscriptions', account] for account in (FIRST, SECOND)]
    assert all(f'/subscriptions/{account}/' in path for path, account in zip(paths, (FIRST, SECOND)))


def test_numbers_and_outcomes_are_the_sum_of_the_scopes(report, assessment):
    for one in report.results.findings:
        parts = [part for scope in assessment.scopes for part in scope.findings if part.rule_id == one.rule_id]
        assert one.numbers == tuple(map(sum, zip(*(part.numbers for part in parts))))
        assert one.lacks_data == any(part.lacks_data for part in parts)


def test_each_flagged_rule_of_one_group_keeps_its_own_evidence(report):
    flagged = finding(report, BROAD).flagged
    assert len({path_of(item) for item in flagged}) == 4
    saved = to_payload(report)['services']['network']['findings'][BROAD]
    observed = {row['resource_path']: row['observed_attributes'] for row in saved['evaluation_summary']['observations']}
    for item in flagged:
        assert item.resource.kind == 'security_rule'
        assert observed[path_of(item)]['ruleId'] == item.resource.id


def test_a_refused_subscription_limits_its_services_and_not_the_directory(report):
    status = to_payload(report)['collection_status']
    assert (status['status'], status['complete']) == ('partial', False)
    assert all(one.lacks_data for one in report.results.findings if one.service != 'aad')
    refused, = (scope for scope in report.details.scopes if scope.id == REFUSED)
    assert not refused.verified and {gap.status for gap in refused.gaps} == {GapStatus.DENIED}
    assert not any(gap.status is GapStatus.DENIED for gap in report.results.inventory.gaps_of('aad'))


def test_no_visible_subscription_is_an_incomplete_report():
    report = report_of(assessed(Cloud({'/subscriptions': []}, subscriptions=()), {'storageaccounts'}, requested=()))
    payload = to_payload(report)
    assert not payload['collection_status']['complete']
    assert 'azure_no_scope_assessed' in {issue['reason_code'] for issue in payload['collection_status']['issues']}


@pytest.mark.parametrize('suffix', ['.js', '.db'])
def test_a_file_says_what_the_report_says(tmp_path, report, suffix):
    path = written(tmp_path, report, suffix)
    payload = read_tenant_report(path)
    assert payload == to_payload(report)
    assert from_payload(payload).details == report.details
    assert SECRET.encode() not in path.read_bytes() and b'synthetic-value' not in path.read_bytes()
    shared = from_schema_1(payload)
    assert shared.carried.corrections() == [] and to_schema_1(shared.results, shared.carried) == payload
    assert [one.status for one in shared.results.findings] == [one.status for one in report.results.findings]


def test_a_secure_subscription_does_not_hide_an_insecure_one():
    cloud = Cloud(subscriptions=(FIRST, SECOND)).put(FIRST, STORAGE, storage(FIRST, https_only=True))
    cloud.put(SECOND, STORAGE, storage(SECOND))
    found = finding(report_of(assessed(cloud, {'storageaccounts'}, (FIRST, SECOND))), HTTPS)
    assert (found.status, found.numbers.checked, found.numbers.secure) == (FindingStatus.FLAGGED, 2, 1)
    assert [item.outcome for item in found.flagged] == [Outcome.INSECURE]


def _set(name, value):
    return lambda details: details.__setitem__(name, value)


@pytest.mark.parametrize('damage', [
    _set('version', 2), _set('version', True), _set('tenant_id', FIRST), _set('scopes', {}), _set('scopes', [1]),
    _set('replayable', 'yes'), _set('references', [{'source': 1}]), _set('disputed', [{'path': 'x'}]),
    lambda details: details['scopes'][0].update(kind='planet'),
    lambda details: details['scopes'][0]['gaps'][0].update(status='fine'),
    lambda details: details.pop('exceptions')])
def test_a_damaged_field_is_refused(report, damage):
    payload = copy.deepcopy(to_payload(report))
    damage(payload['azure_details'])
    with pytest.raises(SchemaError, match='azure_details'):
        from_payload(payload)
