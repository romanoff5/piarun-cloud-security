"""A saved report without a read, replayed by a version that has it: no rule decides, and the page says what is missing."""
import asyncio

import pytest

from piarun.contracts.azure import sealed, to_payload
from piarun.engine import path_of
from piarun.model import Outcome
from piarun.report.azure import AzurePage
from piarun.rules.azure import AzureProfile, InfrastructureProfile, rules
from piarun.rules.azure.network import NetworkPolicy
from piarun.scan.azure import AZURE_CATALOG
from piarun.scan.azure.replay import replay, replayed_report
from tests.contract.azure_bridge_harness import FIRST, SECOND, TENANT, Cloud, arm_id, assess, record
from tests.contract.azure_report_cases import REFUSED, assessed, report_of, tenant_cloud


ALL_ANSWERED = 'Every declared read was answered.'
NETWORK, WATCHER = 'Microsoft.Network/virtualNetworks', 'Microsoft.Network/networkWatchers'
VNET = arm_id(FIRST, NETWORK, 'v')
RULES = rules(AzureProfile(infrastructure=InfrastructureProfile(
    network=NetworkPolicy(required_vnet_flow_log_ids=frozenset({VNET})))))
DECIDING = {'mysqldatabase.firewall_rules': Outcome.INSECURE, 'postgresqldatabase.firewall_rules': Outcome.INSECURE,
            'sqldatabase.firewall_rules': Outcome.INSECURE, 'network.flow_logs': Outcome.SECURE}


def _cloud():
    """Databases that the whole Internet can reach, and a network with the flow log that a policy asks for."""
    cloud = tenant_cloud()
    for kind in ('Microsoft.DBforMySQL/flexibleServers', 'Microsoft.DBforPostgreSQL/flexibleServers'):
        server = arm_id(FIRST, kind, 'open')
        cloud.put(FIRST, kind, record(server, properties={'network': {'publicNetworkAccess': 'Enabled'}}))
        cloud.replies[f'{server}/firewallRules'] = [record(f'{server}/firewallRules/all', properties={
            'startIpAddress': '0.0.0.0', 'endIpAddress': '255.255.255.255'})]
    watcher = arm_id(FIRST, WATCHER, 'w')
    cloud.put(FIRST, NETWORK, record(VNET, properties={})).put(FIRST, WATCHER, record(watcher, properties={}))
    cloud.replies[f'{watcher}/flowLogs'] = [record(f'{watcher}/flowLogs/log', properties={
        'targetResourceId': VNET, 'enabled': True, 'storageId': arm_id(FIRST, 'Microsoft.Storage/storageAccounts', 'one'),
        'retentionPolicy': {'enabled': True, 'days': 90}})]
    return cloud


@pytest.fixture(scope='module')
def report():
    services, requested = AZURE_CATALOG.services, (FIRST, SECOND, REFUSED)
    return report_of(asyncio.run(assess(_cloud(), services, requested=requested, rules=RULES)))


def _without(node, kind):
    if isinstance(node, dict):
        node.pop(kind, None)
        for inside in node.values():
            _without(inside, kind)


def _replayed_without(report, operation):
    """As if a version without the read had written the file: it has neither its record nor its objects."""
    payload = to_payload(report)
    details = payload['azure_details']
    details['reads'] = [read for read in details['reads'] if read['key'] != operation.key]
    _without(payload['services'][operation.service], operation.kind)
    return replayed_report(replay(sealed(payload), 'later', RULES))


def _outcomes(results, using=None):
    return {(one.service, one.rule_id, path_of(item)): item.outcome for one in results.findings for item in one.items
            if using is None or item.evidence.source == using}


def _page(report):
    return AzurePage('synthetic', report.details).render(report.results)


@pytest.mark.parametrize('operation', AZURE_CATALOG.operations, ids=lambda one: one.key)
def test_nothing_is_decided_from_a_read_that_the_file_does_not_have(report, operation):
    before, again = _outcomes(report.results), _replayed_without(report, operation)
    after = _outcomes(again.results).items()
    assert not {item: outcome for item, outcome in after if outcome not in (before.get(item), Outcome.UNKNOWN)}
    assert operation.key in {gap.operation for gap in again.results.inventory.gaps_of(operation.service)}
    assert f'<td><code>azure_read_not_in_saved_report</code></td><td><code>{operation.key}</code></td>' in _page(again)


@pytest.mark.parametrize('key', DECIDING)
def test_the_tenant_has_what_these_rules_decide_from(report, key):
    """Otherwise the test above would pass for them without a proof."""
    operation, = (one for one in AZURE_CATALOG.operations if one.key == key)
    assert DECIDING[key] in _outcomes(report.results, using=key).values()
    after = set(_outcomes(_replayed_without(report, operation).results, using=key).values())
    assert Outcome.UNKNOWN in after and not after & {Outcome.SECURE, Outcome.INSECURE}


def test_the_page_names_every_gap_of_the_results(report):
    nothing = report_of(assessed(Cloud({'/subscriptions': []}), {'storageaccounts'}, ()))
    for one in (report, nothing):
        page = _page(one)
        assert one.results.inventory.gaps and ALL_ANSWERED not in page
        assert not [gap.reason for gap in one.results.inventory.gaps if f'<code>{gap.reason}</code>' not in page]
    assert '<code>azure_no_scope_assessed</code>' in _page(nothing)


def test_a_gap_of_a_subscription_is_not_listed_for_the_tenant_again(report):
    _, found = _page(report).split('id="gaps"')
    rows = found.split('</section>')[0].split('<tr>')
    assert [row for row in rows if REFUSED in row]
    assert not [row for row in rows if TENANT in row and '<code>permission_denied</code>' in row]


def test_the_page_says_that_all_was_answered_only_without_a_gap():
    whole = report_of(assessed(tenant_cloud(), {'storageaccounts'}, (FIRST,)))
    assert whole.results.is_complete is False and whole.results.inventory.gaps == () and ALL_ANSWERED in _page(whole)
