"""Compare plausible historical mappings on synthetic evidence before accepting an exception alias."""

import asyncio
from types import SimpleNamespace

import pytest

from ScoutSuite.bridge.azure_identity import EQUIVALENT_RULES
from ScoutSuite.bridge.rulesets import Ruleset
from ScoutSuite.providers.azure.resources.keyvault.vaults import Vaults
from ScoutSuite.providers.azure.resources.sqldatabase.transparent_data_encryptions import TransparentDataEncryptions
from piarun.contracts import from_schema_1, to_schema_1
from piarun.engine import AssessmentEngine
from piarun.model import Place, Results
from piarun.rules.azure import AzureProfile, InfrastructureProfile, rules
from piarun.rules.azure.storage_recovery import RecoveryPolicy
from tests.contract.azure_bridge_harness import FIRST, RUN, TENANT, Cloud, arm_id, assess, finding_of, record


VAULT, SERVER, SITE = 'Microsoft.KeyVault/vaults', 'Microsoft.Sql/servers', 'Microsoft.Web/sites'
STORAGE = 'Microsoft.Storage/storageAccounts'


def earlier(rule_id, service, collection, resource):
    """The finding of an inherited rule about one resource in the form that the inherited collector gives it."""
    report = to_schema_1(Results(Place('azure', TENANT), RUN))
    report['services'] = {service: {'subscriptions': {FIRST: {collection: {'one': {'id': 'one', 'name': 'one', **resource}}}}}}
    read = from_schema_1(report).results
    rule, = (rule for rule in Ruleset('azure', 'default').rules if rule.id == rule_id)
    finding, = AssessmentEngine().evaluate(read.account, read.inventory, [rule])
    return finding.level.value, sorted({item.outcome.value for item in finding.items})


def isolated(rule_id, service, cloud, **request):
    results, = asyncio.run(assess(cloud, {service}, **request)).scopes
    finding = finding_of(results, rule_id)
    return finding.level.value, sorted({item.outcome.value for item in finding.items})


def vault(**settings):
    """The same vault, with what ARM left out, for both routes. The SDK model has None for a missing setting."""
    known = {'enable_soft_delete': None, 'enable_purge_protection': None, 'enable_rbac_authorization': None,
             'network_acls': None, **settings}
    raw = SimpleNamespace(id=arm_id(FIRST, VAULT, 'one'), name='one', type=VAULT, location='westeurope', tags=None,
                          additional_properties={}, properties=SimpleNamespace(**known))
    _, parsed = Vaults(None, FIRST)._parse_key_vault(raw)
    names = {'enable_soft_delete': 'enableSoftDelete', 'enable_purge_protection': 'enablePurgeProtection',
             'enable_rbac_authorization': 'enableRbacAuthorization'}
    cloud = Cloud().put(FIRST, VAULT, record(raw.id, properties={names[name]: value for name, value in settings.items()}))
    return {name: value for name, value in parsed.items() if isinstance(value, bool)}, cloud


@pytest.mark.parametrize('settings, before, after', [
    ({'enable_purge_protection': True}, ['insecure'], ['secure']),  # The only difference: soft delete is not reported.
    ({'enable_soft_delete': True, 'enable_purge_protection': True}, ['secure'], ['secure']),
    ({'enable_soft_delete': False, 'enable_purge_protection': True}, ['insecure'], ['insecure']),
    ({'enable_soft_delete': True}, ['insecure'], ['insecure']),
    ({'enable_soft_delete': False}, ['insecure'], ['insecure']),
    ({}, ['insecure'], ['insecure']),
])
def test_vault_recovery_differs_only_without_soft_delete_evidence(settings, before, after):
    parsed, cloud = vault(**settings)
    assert earlier('keyvault-not-recoverable', 'keyvault', 'vaults', parsed) == ('warning', before)
    assert isolated('azure.key-vault.purge-protection-disabled', 'keyvault', cloud) == ('warning', after)


@pytest.mark.parametrize('settings, outcome', [
    ({'enable_rbac_authorization': True}, ['secure']), ({'enable_rbac_authorization': False}, ['insecure']),
    ({}, ['insecure']),
])
def test_vault_authorization_differs_only_in_level(settings, outcome):
    parsed, cloud = vault(**settings)
    assert earlier('keyvault-rbac-authorization-disabled', 'keyvault', 'vaults', parsed) == ('warning', outcome)
    assert isolated('azure.key-vault.legacy-authorization-mode', 'keyvault', cloud) == ('review', outcome)


def test_database_encryption_differs_when_its_state_is_missing():
    encryption = TransparentDataEncryptions(None, 'rg', 'server', 'data', FIRST)
    encryption._parse_encryptions(SimpleNamespace(status=None))
    server, database = arm_id(FIRST, SERVER, 'server'), arm_id(FIRST, f'{SERVER}/databases', 'server/data')
    cloud = Cloud({f'{server}/databases': [record(database, properties={})]}).put(FIRST, SERVER, record(server, properties={}))
    databases = {'databases': {'data': {'id': 'data', 'name': 'data', **encryption}}}
    before = earlier('sqldatabase-databases-no-transparent-data-encryption', 'sqldatabase', 'servers', databases)
    assert before == ('warning', ['insecure'])
    assert isolated('azure.sql.database-tde-disabled', 'sqldatabase', cloud) == ('warning', ['unknown'])


def test_app_service_https_differs_in_level_and_slots():
    site, slot = arm_id(FIRST, SITE, 'web'), arm_id(FIRST, f'{SITE}/slots', 'web/next')
    cloud = Cloud({f'{site}/slots': [record(slot, properties={'httpsOnly': False})]}).put(
        FIRST, SITE, record(site, properties={'httpsOnly': True}))
    assert earlier('appservice-http-allowed', 'appservice', 'web_apps', {'https_only': True}) == ('danger', ['secure'])
    assert isolated('azure.app-service.https-only-disabled', 'appservice', cloud) == ('warning', ['insecure', 'secure'])


def test_sql_admin_requires_more_than_the_presence_of_a_login():
    server = arm_id(FIRST, SERVER, 'one')
    admin = f'{server}/administrators/ActiveDirectory'
    cloud = Cloud({f'{server}/administrators': [
        record(admin, properties={'administratorType': 'ActiveDirectory', 'login': 'Synthetic Operator'})
    ]}).put(FIRST, SERVER, record(server, properties={}))
    legacy = earlier('sqldatabase-servers-no-ad-admin-configured', 'sqldatabase', 'servers',
                     {'ad_admin': {'login': 'Synthetic Operator'}})

    assert legacy == ('warning', ['secure'])
    assert isolated('azure.sql.entra-administrator-missing', 'sqldatabase', cloud) == ('warning', ['unknown'])


def test_soft_delete_enabled_does_not_establish_the_required_retention():
    account = arm_id(FIRST, STORAGE, 'one')
    blob = f'{account}/blobServices/default'
    service = record(blob, properties={'deleteRetentionPolicy': {'enabled': True, 'days': 7}})
    cloud = Cloud({blob: service}).put(FIRST, STORAGE, record(account, properties={}))
    legacy = earlier('storageaccount-soft-delete-enabled', 'storageaccounts', 'storage_accounts',
                     {'blob_services': {'default': {'id': 'default', 'soft_delete_enabled': True}}})
    profile = AzureProfile(infrastructure=InfrastructureProfile(blob_recovery=RecoveryPolicy(blob_soft_delete_days=14)))

    assert legacy == ('warning', ['secure'])
    assert isolated('azure.storage.blob-soft-delete-required', 'storageaccounts', cloud, rules=rules(profile)) == (
        'warning', ['insecure'])


def test_none_of_them_has_an_alias():
    assert not {rule.legacy_rule_id for rule in EQUIVALENT_RULES} & {
        'keyvault-not-recoverable', 'keyvault-rbac-authorization-disabled', 'appservice-http-allowed',
        'sqldatabase-databases-no-transparent-data-encryption', 'sqldatabase-servers-no-ad-admin-configured',
        'storageaccount-soft-delete-enabled'}
