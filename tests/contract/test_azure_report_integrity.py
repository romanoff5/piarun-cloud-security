"""What an independent review of the Azure report found: missing reads, partial lists, damaged files and real subscriptions."""
import asyncio
import copy

import pytest

from piarun.contracts import SchemaError
from piarun.contracts.azure import read_tenant_report, sealed, to_payload, write_tenant_report
from piarun.model import FindingStatus
from piarun.providers.azure.collectors.catalog import CollectorCatalog
from piarun.report.azure import AzurePage
from piarun.rules.azure import AzureProfile, rules
from piarun.rules.azure.identity import IdentityPolicy
from piarun.scan.azure import AZURE_CATALOG
from piarun.scan.azure.replay import replay, replayed_report
from tests.contract.azure_bridge_harness import FIRST, OTHER_TENANT, SECOND, TENANT, Cloud, assess
from tests.contract.azure_report_cases import REFUSED, STORAGE, assessed, finding, report_of, storage


CONTAINERS, ANONYMOUS = 'storageaccounts.blob_containers', 'azure.storage.anonymous-blob-container'
DIRECTORY = AzureProfile(identity=IdentityPolicy(conditional_access_policy_ids=frozenset({OTHER_TENANT})))
CLEAN = (FindingStatus.SECURE, FindingStatus.NOT_APPLICABLE)


@pytest.fixture(scope='module')
def report():
    return report_of(assessed())


@pytest.mark.parametrize('suffix', ['.js', '.db'])
def test_what_arm_says_about_a_subscription_is_in_the_files(tmp_path, suffix):
    cloud = Cloud().put(FIRST, STORAGE, storage(FIRST))
    observed = cloud.replies[f'/subscriptions/{FIRST}']['tags']
    labels = ('storage-accountKey', 'db-password', 'sas', 'sasToken', 'storageSasToken', 'dbClientSecretValue')
    observed.update(dict.fromkeys(labels, 'PLANTED-SUBSCRIPTION-SECRET'))
    report = report_of(assessed(cloud, {'storageaccounts'}, (FIRST,)))
    path = tmp_path / f'results{suffix}'
    write_tenant_report(path, report)
    observed = {scope['id']: scope['observed'] for scope in read_tenant_report(path)['azure_details']['scopes']}
    assert observed[FIRST] == {
        'display_name': 'Synthetic 1', 'state': 'Enabled', 'authorization_source': 'RoleBased',
        'tags': {'department': 'Synthetic'}, 'managed_by_tenants': [OTHER_TENANT],
        'policies': {'quotaId': 'Synthetic_2026', 'spendingLimit': 'Off'}}
    page = AzurePage('synthetic', report.details).render(report.results)
    assert 'Synthetic_2026' in page and OTHER_TENANT in page
    assert 'PLANTED-SUBSCRIPTION-SECRET' not in page and b'PLANTED-SUBSCRIPTION-SECRET' not in path.read_bytes()


@pytest.mark.parametrize('suffix', ['.js', '.db'])
def test_replay_does_not_republish_credential_named_tags(tmp_path, report, suffix):
    payload = to_payload(report)
    redacted = 'PLANTED-OLDER-TAG-CREDENTIAL'
    retained = {'owner': 'owner@example.com', 'sas-token-expiry': '2027-01-01'}
    tags = {**retained, **dict.fromkeys(('db-password', 'sasToken', 'storageSasToken', 'dbClientSecretValue'), redacted)}
    resources = payload['services']['storageaccounts']['regions']['westeurope']['subscriptions'][FIRST]['storage_account']
    identity, record = next(iter(resources.items()))
    record['tags'] = tags.copy()
    details = payload['azure_details']
    next(scope for scope in details['scopes'] if scope['id'] == FIRST)['observed']['tags'] = tags.copy()
    details['disputed'].append({'path': identity, 'properties': {'tags': tags.copy()}})
    older = sealed(payload)
    again = replayed_report(replay(older, 'later'))
    path = tmp_path / f'results{suffix}'
    write_tenant_report(path, again)

    saved = read_tenant_report(path)
    page = AzurePage('synthetic', again.details).render(again.results)
    assert redacted in repr(older)
    assert redacted not in repr(saved) and redacted not in page
    assert again.details.disputed[-1].properties['tags'] == retained
    assert next(scope for scope in again.details.scopes if scope.id == FIRST).observed['tags'] == retained
    account, = (one for one in again.results.inventory.resources if one.ref.id == identity)
    assert account.tags == retained


def saved_without(key):
    """A report of a version that did not have one of the reads of today."""
    payload = to_payload(report_of(assessed(Cloud().put(FIRST, STORAGE, storage(FIRST)), {'storageaccounts'}, (FIRST,))))
    details = payload['azure_details']
    details['reads'] = [read for read in details['reads'] if read['key'] != key]
    return payload


def test_a_replay_knows_which_reads_the_file_did_not_have():
    again = replayed_report(replay(sealed(saved_without(CONTAINERS)), 'later'))
    found = finding(again, ANONYMOUS)
    assert (found.status, found.numbers.checked) == (FindingStatus.INCOMPLETE, 0)
    assert ('azure_read_not_in_saved_report', CONTAINERS) in {
        (gap.reason, gap.operation) for gap in found.gaps}


def test_another_api_version_is_another_read():
    payload = saved_without('nothing')
    next(read for read in payload['azure_details']['reads'] if read['key'] == CONTAINERS)['version'] = '2000-01-01'
    assert finding(replayed_report(replay(sealed(payload), 'later')), ANONYMOUS).status is FindingStatus.INCOMPLETE


def test_a_read_that_this_version_does_not_know_prevents_a_replay(report):
    fewer = CollectorCatalog(tuple(one for one in AZURE_CATALOG.operations if one.key != CONTAINERS))
    with pytest.raises(SchemaError, match='azure_details.reads'):
        replay(to_payload(report), 'later', catalog=fewer)


def listed(*, denied):
    """Every visible subscription, where the list has a second page."""
    cloud = Cloud(subscriptions=(FIRST, SECOND)).put(FIRST, STORAGE, storage(FIRST, https_only=True))
    first, second = (cloud.replies[f'/subscriptions/{name}'] for name in (FIRST, SECOND))
    link = 'https://management.azure.com/subscriptions?api-version=2022-12-01&$skiptoken=next'
    cloud.replies['/subscriptions'] = {'value': [first], 'nextLink': link}
    cloud.replies['/subscriptions?next'] = 403 if denied else {'value': [second]}
    services = {'storageaccounts', 'aad'}
    return report_of(asyncio.run(assess(cloud, services, requested=(), rules=rules(DIRECTORY))))


def test_no_rule_is_clean_when_subscriptions_can_be_missing():
    partial = listed(denied=True)
    assert [scope.id for scope in partial.details.scopes] == [TENANT, FIRST]
    of_subscriptions = [one for one in partial.results.findings if one.service != 'aad']
    assert of_subscriptions and not [one.rule_id for one in of_subscriptions if one.status in CLEAN]
    again = replayed_report(replay(to_payload(partial), partial.results.run.version, rules(DIRECTORY)))
    assert again.results == partial.results
    whole = listed(denied=False)
    of_directory = [[one for one in report.results.findings if one.service == 'aad'] for report in (partial, whole)]
    assert of_directory[0] and of_directory[0] == of_directory[1]
    assert [one.rule_id for one in whole.results.findings if one.status in CLEAN]


def _without_gaps(payload):
    for scope in payload['azure_details']['scopes']:
        scope['gaps'] = []


def _renamed(payload):
    for region in payload['services']['network']['regions'].values():
        for inside in region.get('subscriptions', {}).values():
            for group in inside.get('network_security_group', {}).values():
                group['security_rulf'] = group.pop('security_rule')


def _without_refused(payload):
    details = payload['azure_details']
    details['scopes'] = [scope for scope in details['scopes'] if scope['id'] != REFUSED]


def _without_seal(payload):
    del payload['azure_details']['digest']


@pytest.mark.parametrize('damage', [_without_gaps, _renamed, _without_refused, _without_seal])
def test_a_file_that_is_not_as_it_was_written_is_not_replayed(report, damage):
    payload = copy.deepcopy(to_payload(report))
    damage(payload)
    with pytest.raises(SchemaError, match='azure_details.digest'):
        replay(payload, 'later')
