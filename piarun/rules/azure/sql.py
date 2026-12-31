"""Azure SQL Database control-plane network, identity and encryption rules."""

from collections.abc import Iterable
from dataclasses import dataclass
from functools import partial
import re

from piarun.model import CheckedItem, Inventory, Level, Outcome, Resource, RuleText
from piarun.rules.azure._database_network import FirewallMode, ipv4_range, matches
from piarun.rules.azure._rule import AzureRule, boolean, children, enum, field, item, object_id, observed, operation_unread


_SERVER = ('sql_server',)
_DATABASE = ('sql_database',)
_SERVERS = 'https://learn.microsoft.com/en-us/rest/api/sql/servers/list'
_DATABASES = 'https://learn.microsoft.com/en-us/rest/api/sql/databases/list-by-server'
_FIREWALL = 'sqldatabase.firewall_rules'
_ENTRA = 'sqldatabase.entra_administrators'
_LOGIN = re.compile(r"[\w. @'()-]{1,256}")


@dataclass(frozen=True, slots=True)
class SqlPolicy:
    broad_ipv4_minimum: int = 2 ** 32
    require_entra_only: bool = False
    require_server_cmk: bool = False

    def __post_init__(self) -> None:
        if type(self.broad_ipv4_minimum) is not int or not 1 <= self.broad_ipv4_minimum <= 2 ** 32:
            raise ValueError('SQL broad firewall threshold must be a positive IPv4 range size')


def _firewall(mode: FirewallMode, minimum: int, server: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    access = enum(field(server, 'properties.publicNetworkAccess'), 'Enabled', 'Disabled', 'SecuredByPerimeter')
    if access == 'Disabled':
        yield item(server, _FIREWALL, Outcome.NOT_APPLICABLE, {'publicNetworkAccess': access})
        return
    rules = tuple(children(inventory, server, 'sql_firewall_rule'))
    for rule in rules:
        bounds = ipv4_range(rule)
        outcome = observed(not matches(bounds, mode, minimum) if access == 'Enabled' and bounds else None)
        start, end = map(str, bounds) if bounds else (None, None)
        yield item(server, _FIREWALL, outcome, {'publicNetworkAccess': access, 'firewallRuleId': rule.ref.id,
                                               'startIpAddress': start, 'endIpAddress': end}, key=rule.ref.id)
    unread = operation_unread(inventory, server, _FIREWALL, server.ref.id)
    if not rules or unread:
        outcome = observed(True if access == 'Enabled' and not unread else None)
        yield item(server, _FIREWALL, outcome, {'publicNetworkAccess': access, 'firewallInventoryRead': not unread})


def _admin(server: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    admins = tuple(_admin_record(entry) for entry in children(inventory, server, 'sql_entra_administrator'))
    unread = operation_unread(inventory, server, _ENTRA, server.ref.id)
    if any(entry['login'] and entry['principalId'] and entry['tenantId'] and entry['type'] for entry in admins):
        outcome = Outcome.SECURE
    else:
        outcome = observed(None if admins or unread else False)
    yield item(server, _ENTRA, outcome, {'administrators': admins, 'administratorInventoryRead': not unread})


def _admin_record(admin: Resource) -> dict:
    login = field(admin, 'properties.login')
    return {'id': admin.ref.id, 'login': login if isinstance(login, str) and _LOGIN.fullmatch(login) else None,
            'tenantId': object_id(field(admin, 'properties.tenantId')),
            'principalId': object_id(field(admin, 'properties.sid')),
            'type': enum(field(admin, 'properties.administratorType'), 'ActiveDirectory')}


def _tde(database: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    records = tuple(children(inventory, database, 'sql_transparent_data_encryption'))
    policy = records[0] if len(records) == 1 else None
    state = enum(field(policy, 'properties.state'), 'Enabled', 'Disabled') if policy else None
    outcome = observed(state == 'Enabled' if state else None)
    if system_database(database):
        outcome = Outcome.NOT_APPLICABLE
    yield item(database, 'sqldatabase.transparent_data_encryption', outcome,
               {'policyId': policy.ref.id if policy else None, 'state': state})


def system_database(database: Resource) -> bool:
    return database.ref.id.casefold().endswith('/databases/master')


def _entra_only(server: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    policies = tuple(children(inventory, server, 'sql_entra_only'))
    entry = policies[0] if len(policies) == 1 else None
    state = boolean(field(entry, 'properties.azureADOnlyAuthentication')) if entry else None
    yield item(server, 'sqldatabase.entra_only', observed(state),
               {'policyId': entry.ref.id if entry else None, 'azureADOnlyAuthentication': state})


def _protector(server: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    policies = tuple(children(inventory, server, 'sql_server_encryption_protector'))
    entry = policies[0] if len(policies) == 1 else None
    mode = enum(field(entry, 'properties.serverKeyType'), 'ServiceManaged', 'AzureKeyVault') if entry else None
    yield item(server, 'sqldatabase.server_encryption_protector', observed(mode == 'AzureKeyVault' if mode else None),
               {'protectorId': entry.ref.id if entry else None, 'serverKeyType': mode,
                'serverKeyName': object_id(field(entry, 'properties.serverKeyName')) if entry else None})


def rules(policy: SqlPolicy) -> tuple[AzureRule, ...]:
    configured = [
        AzureRule('azure.sql.broad-public-firewall-range', 'sqldatabase', Level.DANGER, _SERVER,
                  RuleText('Public SQL server firewall admits a broad IPv4 range',
                           'A broad range lets more sources reach the server authentication boundary.',
                           'Limit the firewall to required source ranges or use private access.', (_SERVERS,)),
                  partial(_firewall, FirewallMode.WIDE, policy.broad_ipv4_minimum)),
        AzureRule('azure.sql.azure-services-firewall-exception', 'sqldatabase', Level.DANGER, _SERVER,
                  RuleText('Public SQL server admits Azure services',
                           'The Azure-services firewall exception admits sources beyond the server subscription.',
                           'Remove the exception and configure only approved network paths.', (_SERVERS,)),
                  partial(_firewall, FirewallMode.AZURE_SERVICES, policy.broad_ipv4_minimum)),
        AzureRule('azure.sql.entra-administrator-missing', 'sqldatabase', Level.WARNING, _SERVER,
                  RuleText('SQL server has no Microsoft Entra administrator',
                           'Entra-based administration is unavailable without an assigned administrator.',
                           'Configure a named Entra administrator for the server.', (_SERVERS,)), _admin),
        AzureRule('azure.sql.database-tde-disabled', 'sqldatabase', Level.WARNING, _DATABASE,
                  RuleText('SQL database transparent data encryption is disabled',
                           'Database files and backups lack the encryption supplied by TDE.',
                           'Enable transparent data encryption for the database.', (_DATABASES,)), _tde),
    ]
    if policy.require_entra_only:
        configured.append(AzureRule(
            'azure.sql.entra-only-authentication-required', 'sqldatabase', Level.WARNING, _SERVER,
            RuleText('SQL server allows non-Entra authentication', 'SQL logins bypass the Entra-only requirement.',
                     'Migrate server access to Entra identities and enable Entra-only authentication.', (_SERVERS,)),
            _entra_only))
    if policy.require_server_cmk:
        configured.append(AzureRule(
            'azure.sql.customer-managed-protector-required', 'sqldatabase', Level.REVIEW, _SERVER,
            RuleText('SQL server TDE protector is service-managed', 'The profile requires customer control of the key.',
                     'Configure the approved Azure Key Vault encryption protector.', (_SERVERS,)), _protector))
    return tuple(configured)
