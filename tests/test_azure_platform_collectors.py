"""Offline service contracts for the Azure database, monitoring and web collectors."""
import asyncio
import json
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

from piarun.model import GapStatus, Inventory
from piarun.providers.azure.collectors import appservice, defender, monitor, mysql, postgresql, sql
from piarun.providers.azure.collectors.catalog import CollectorCatalog
from piarun.providers.azure.collectors.provider import AzureCollectorProvider, CollectorDependencies, CollectorOptions
from piarun.providers.azure.evidence import Subscription
from piarun.providers.azure.options import CredentialMode, CredentialOptions, PUBLIC
from piarun.providers.azure.transport import HttpResponse
from piarun.providers.contract import Selection

_SUB = '11111111-1111-4111-8111-111111111111'
_TENANT = '22222222-2222-4222-8222-222222222222'
_CLIENT = '33333333-3333-4333-8333-333333333333'
_SCOPE = f'/subscriptions/{_SUB}'
_GROUP = f'{_SCOPE}/resourceGroups/fixture'
_ACCOUNT = Subscription(_SCOPE, _SUB, _TENANT, 'Enabled')


class OfflineCredential:
    async def get_token(self, scope, **kwargs):
        assert scope == PUBLIC.arm_scope and not kwargs
        return SimpleNamespace(token='fixture-token')

    async def close(self):
        pass


class OfflineTransport:
    def __init__(self, routes):
        self.routes = dict(routes)
        self.requests = []

    async def send(self, request):
        target = urlsplit(request.url)
        self.requests.append(target.path)
        assert request.method == 'GET' and target.hostname == 'management.azure.com'
        assert request.authorization == 'Bearer fixture-token'
        assert not request.follow_redirects and not request.trust_env
        version, status, payload = self.routes.pop(target.path)
        assert parse_qs(target.query) == {'api-version': [version]}
        return HttpResponse(status, json.dumps(payload).encode('utf-8'))

    async def aclose(self):
        pass


def _collect(module, service, suffixes, routes):
    catalog = CollectorCatalog(tuple(op for op in module.OPERATIONS if op.key.partition('.')[2] in suffixes), module.GAPS)
    options = CollectorOptions(catalog=catalog)
    auth = CredentialOptions(CredentialMode.SERVICE_PRINCIPAL, _TENANT, _CLIENT, 'fixture-secret')
    transport = OfflineTransport(routes)
    dependencies = CollectorDependencies(credential_factory=lambda _: OfflineCredential(), transport_factory=lambda: transport)
    provider = AzureCollectorProvider(_ACCOUNT, auth, options, dependencies=dependencies)

    async def collect():
        return Inventory.of([item async for item in provider.collect(Selection(frozenset({service})), parallel=1)])

    inventory = asyncio.run(collect())
    assert not transport.routes and sorted(transport.requests) == sorted(routes)
    return inventory


def _row(identifier, **properties):
    tail = identifier.rsplit('/providers/', maxsplit=1)[-1].split('/')
    return {'id': identifier, 'name': tail[-1], 'type': '/'.join((tail[0], *tail[1::2])), 'properties': properties}


def _listed(version, *rows):
    return version, 200, {'value': rows}


def _with_kind(inventory, kind):
    row, = (row for row in inventory.resources if row.ref.kind == kind)
    return row


def test_sql_auditing_distinguishes_server_and_database_and_fails_closed_on_unsafe_url():
    version = '2023-08-01'
    servers = '/providers/Microsoft.Sql/servers'
    server = f'{_GROUP}{servers}/sql-fixture'
    database = f'{server}/databases/database-fixture'
    server_audit = f'{server}/auditingSettings/default'
    database_audit = f'{database}/auditingSettings/default'
    server_policy = _row(server_audit, state='Enabled', storageEndpoint='https://sqlfixture.blob.core.windows.net/',
                         storageAccountAccessKey='fixture-only-key', isAzureMonitorTargetEnabled=False)
    database_policy = {'id': database, 'name': 'default', 'type': 'Microsoft.Sql/servers/databases/auditingSettings',
                       'properties': {'state': 'Disabled', 'storageEndpoint': 'https://storage.example/?sig=fixture'}}
    firewall = _row(f'{server}/firewallRules/azure-services', startIpAddress='0.0.0.0', endIpAddress='0.0.0.0')
    inventory = _collect(sql, 'sqldatabase', (
        'servers', 'databases', 'firewall_rules', 'server_auditing', 'database_auditing',
    ), {
        f'{_SCOPE}{servers}': _listed(version, _row(server, publicNetworkAccess='Enabled')),
        f'{server}/databases': _listed(version, _row(database, databaseId=_CLIENT)),
        f'{server}/firewallRules': _listed(version, firewall),
        server_audit: (version, 200, server_policy), database_audit: (version, 200, database_policy),
    })
    observed = _with_kind(inventory, 'sql_server_auditing').properties['properties']
    assert observed == {'state': 'Enabled', 'storageEndpoint': 'https://sqlfixture.blob.core.windows.net/',
                        'isAzureMonitorTargetEnabled': False}
    observed_database = _with_kind(inventory, 'sql_database_auditing')
    assert observed_database.ref.id == database_audit and observed_database.properties['id'] == database
    assert observed_database.properties['properties'] == {'state': 'Disabled'}
    assert _with_kind(inventory, 'sql_firewall_rule').properties['properties'] == firewall['properties']
    assert any(gap.operation == f'sqldatabase.database_auditing:{database}' for gap in inventory.gaps)


def test_postgresql_keeps_private_network_and_backup_when_tls_parameter_is_denied():
    version = '2024-08-01'
    servers = '/providers/Microsoft.DBforPostgreSQL/flexibleServers'
    server = f'{_GROUP}{servers}/pg-fixture'
    subnet = f'{_GROUP}/providers/Microsoft.Network/virtualNetworks/network-fixture/subnets/db'
    network = {'publicNetworkAccess': 'Disabled', 'delegatedSubnetResourceId': subnet}
    backup = {'backupRetentionDays': 28, 'geoRedundantBackup': 'Enabled', 'earliestRestoreDate': '2026-12-01T10:00:00Z'}
    raw = _row(server, version='16', network=network, backup=backup, administratorLoginPassword='fixture-only-password')
    inventory = _collect(postgresql, 'postgresqldatabase', ('servers', 'parameter_require_secure_transport'), {
        f'{_SCOPE}{servers}': _listed(version, raw),
        f'{server}/configurations/require_secure_transport': (version, 403, {}),
    })
    observed = _with_kind(inventory, 'postgresql_flexible_server').properties['properties']
    assert observed == {'version': '16', 'network': network, 'backup': backup}
    assert any(gap.operation == f'postgresqldatabase.parameter_require_secure_transport:{server}'
               and gap.status is GapStatus.DENIED for gap in inventory.gaps)


def test_mysql_keeps_effective_and_configured_tls_without_import_sas():
    version = '2024-12-30'
    servers = '/providers/Microsoft.DBforMySQL/flexibleServers'
    server = f'{_GROUP}{servers}/mysql-fixture'
    parameter = f'{server}/configurations/tls_version'
    values = {'value': 'TLSv1.2,TLSv1.3', 'currentValue': 'TLSv1.2', 'isConfigPendingRestart': True, 'source': 'user'}
    raw = _row(server, version='8.0.21', importSourceProperties={'sasToken': 'fixture-only-sas'},
               network={'publicNetworkAccess': 'Enabled'}, backup={'backupIntervalHours': 24})
    inventory = _collect(mysql, 'mysqldatabase', ('servers', 'firewall_rules', 'parameter_tls_version'), {
        f'{_SCOPE}{servers}': _listed(version, raw), f'{server}/firewallRules': _listed(version),
        parameter: (version, 200, _row(parameter, **values)),
    })
    assert _with_kind(inventory, 'mysql_flexible_parameter').properties['properties'] == values
    observed = _with_kind(inventory, 'mysql_flexible_server').properties['properties']
    assert observed == {'version': '8.0.21', 'network': {'publicNetworkAccess': 'Enabled'},
                        'backup': {'backupIntervalHours': 24}}
    assert {gap.operation for gap in inventory.gaps} == {'mysqldatabase.diagnostic_settings'}


def test_defender_keeps_plan_and_assessment_status_separate():
    root = '/providers/Microsoft.Security'
    pricing = f'{_SCOPE}{root}/pricings/SqlServers'
    resource = f'{_GROUP}/providers/Microsoft.Sql/servers/assessment-fixture'
    assessment = f'{resource}{root}/assessments/{_CLIENT}'
    status = {'code': 'Unhealthy', 'cause': 'Policy', 'statusChangeDate': '2026-04-15T00:00:00Z'}
    inventory = _collect(defender, 'securitycenter', ('pricings', 'assessments'), {
        f'{_SCOPE}{root}/pricings': _listed('2024-01-01', _row(pricing, pricingTier='Free')),
        f'{_SCOPE}{root}/assessments': _listed('2021-06-01', _row(
            assessment, status=status, resourceDetails={'id': resource, 'source': 'Azure'},
            additionalData={'payload': 'fixture-only-detail'},
        )),
    })
    assert _with_kind(inventory, 'defender_pricing').properties['properties'] == {'pricingTier': 'Free'}
    observed = _with_kind(inventory, 'defender_assessment')
    assert observed.ref.id == assessment and observed.properties['properties'] == {
        'status': status, 'resourceDetails': {'id': resource, 'source': 'Azure'},
    }
    assert 'securitycenter.notification_contacts' in {gap.operation for gap in inventory.gaps}


def test_monitor_keeps_action_group_reference_and_legacy_destination():
    root = '/providers/Microsoft.Insights'
    group = f'{_GROUP}{root}/actionGroups/notification-fixture'
    destination = f'{_GROUP}/providers/Microsoft.Storage/storageAccounts/log-fixture'
    profile = _row(f'{_SCOPE}{root}/logprofiles/default', categories=['Write'], storageAccountId=destination)
    alert = _row(f'{_GROUP}{root}/activityLogAlerts/alert-fixture', scopes=[_SCOPE], enabled=True,
                 actions={'actionGroups': [{'actionGroupId': group, 'webhookProperties': {'url': 'fixture-only'}}]})
    inventory = _collect(monitor, 'loggingmonitoring', ('activity_log_alerts', 'log_profiles'), {
        f'{_SCOPE}{root}/activityLogAlerts': _listed('2020-10-01', alert),
        f'{_SCOPE}{root}/logprofiles': _listed('2016-03-01', profile),
    })
    action = _with_kind(inventory, 'activity_log_alert').properties['properties']['actions']['actionGroups'][0]
    assert action == {'actionGroupId': group}
    evidence = _with_kind(inventory, 'activity_log_profile').properties['properties']
    assert evidence == {'categories': ('Write',), 'storageAccountId': destination}
    assert 'loggingmonitoring.resource_diagnostic_settings' in {gap.operation for gap in inventory.gaps}


def test_appservice_keeps_site_publishing_policy_when_slots_are_denied():
    version = '2024-11-01'
    sites = '/providers/Microsoft.Web/sites'
    site = f'{_GROUP}{sites}/web-fixture'
    policies = f'{site}/basicPublishingCredentialsPolicies'
    app = _row(site, httpsOnly=True, reserved=True, siteConfig={'appSettings': [{'value': 'fixture-only'}]})
    inventory = _collect(appservice, 'appservice', ('sites', 'slots', 'site_publishing_policies'), {
        f'{_SCOPE}{sites}': _listed(version, app), f'{site}/slots': (version, 403, {}),
        policies: _listed(version, _row(f'{policies}/scm', allow=False)),
    })
    assert _with_kind(inventory, 'app_service_site').properties['properties'] == {'httpsOnly': True, 'reserved': True}
    assert _with_kind(inventory, 'app_service_site_publishing_policy').properties['properties']['allow'] is False
    assert any(gap.operation == f'appservice.slots:{site}' and gap.status is GapStatus.DENIED for gap in inventory.gaps)
