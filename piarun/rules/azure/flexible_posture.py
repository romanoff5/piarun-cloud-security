"""Configured public admission, private mode, encryption and recovery."""

from collections.abc import Iterable
from dataclasses import dataclass
from functools import partial

from piarun.model import CheckedItem, Inventory, Level, Outcome, Resource, RuleText
from piarun.rules.azure._database_network import FirewallMode, ipv4_range, matches
from piarun.rules.azure._rule import AzureRule, arm_id, children, enum, field, item, observed, operation_unread
from piarun.rules.azure.flexible import Engine


_REFERENCE = 'https://learn.microsoft.com/en-us/azure/role-based-access-control/permissions/databases'


@dataclass(frozen=True, slots=True)
class PosturePolicy:
    broad_ipv4_minimum: int = 2 ** 32
    require_delegated_private_mode: bool = False
    require_cmk: bool = False
    minimum_backup_days: int | None = None
    require_geo_redundant_backup: bool = False

    def __post_init__(self) -> None:
        if type(self.broad_ipv4_minimum) is not int or not 1 <= self.broad_ipv4_minimum <= 2 ** 32:
            raise ValueError('Flexible Server firewall threshold must be a positive IPv4 range size')
        days = self.minimum_backup_days
        if days is not None and (type(days) is not int or days < 1):
            raise ValueError('Flexible Server backup minimum must be a positive number of days')


def _network(server: Resource) -> dict:
    access = enum(field(server, 'properties.network.publicNetworkAccess'), 'Enabled', 'Disabled')
    raw_subnet = field(server, 'properties.network.delegatedSubnetResourceId')
    subnet = arm_id(raw_subnet)
    return {'publicNetworkAccess': access, 'delegatedSubnetId': subnet,
            'delegationUnreadable': raw_subnet is not None and subnet is None}


def _firewall(engine: Engine, minimum: int, mode: FirewallMode, server: Resource,
              inventory: Inventory) -> Iterable[CheckedItem]:
    network = _network(server)
    operation = f'{engine.service}.firewall_rules'
    if network['publicNetworkAccess'] == 'Disabled':
        yield item(server, operation, Outcome.NOT_APPLICABLE, network)
        return
    available = _unambiguous_public_mode(network)
    ranges = tuple(children(inventory, server, f'{engine.name}_firewall_rule'))
    for entry in ranges:
        bounds = ipv4_range(entry)
        outcome = observed(not matches(bounds, mode, minimum) if available and bounds else None)
        start, end = map(str, bounds) if bounds else (None, None)
        evidence = {**network, 'firewallRuleId': entry.ref.id, 'startIpAddress': start, 'endIpAddress': end}
        yield item(server, operation, outcome, evidence, key=entry.ref.id)
    unread = operation_unread(inventory, server, operation, server.ref.id)
    if unread or not ranges:
        outcome = observed(True if available and not unread else None)
        yield item(server, operation, outcome, {**network, 'firewallInventoryRead': not unread})


def _unambiguous_public_mode(network: dict) -> bool:
    return (network['publicNetworkAccess'] == 'Enabled' and not network['delegatedSubnetId']
            and not network['delegationUnreadable'])


def _private_mode(engine: Engine, server: Resource, _: Inventory) -> Iterable[CheckedItem]:
    evidence = _network(server)
    access = evidence['publicNetworkAccess']
    subnet = evidence['delegatedSubnetId']
    if access == 'Enabled' and subnet is None and not evidence['delegationUnreadable']:
        outcome = Outcome.INSECURE
    elif access == 'Disabled' and subnet:
        outcome = Outcome.SECURE
    else:
        outcome = Outcome.UNKNOWN
    yield item(server, f'{engine.service}.servers', outcome, evidence)


def _cmk(engine: Engine, server: Resource, _: Inventory) -> Iterable[CheckedItem]:
    mode = enum(field(server, 'properties.dataEncryption.type'), 'SystemManaged', 'AzureKeyVault')
    identity = arm_id(field(server, 'properties.dataEncryption.primaryUserAssignedIdentityId'))
    outcome = observed(mode == 'AzureKeyVault' if mode else None)
    yield item(server, f'{engine.service}.servers', outcome, {'encryptionType': mode, 'primaryIdentityId': identity})


def _retention(engine: Engine, minimum: int, server: Resource, _: Inventory) -> Iterable[CheckedItem]:
    value = field(server, 'properties.backup.backupRetentionDays')
    days = value if type(value) is int and value >= 1 else None
    yield item(server, f'{engine.service}.servers', observed(days >= minimum if days else None),
               {'backupRetentionDays': days, 'requiredMinimumDays': minimum})


def _geo_backup(engine: Engine, server: Resource, _: Inventory) -> Iterable[CheckedItem]:
    state = enum(field(server, 'properties.backup.geoRedundantBackup'), 'Enabled', 'Disabled')
    yield item(server, f'{engine.service}.servers', observed(state == 'Enabled' if state else None),
               {'geoRedundantBackup': state})


def rules(engine: Engine, policy: PosturePolicy) -> tuple[AzureRule, ...]:
    configured = list(_network_rules(engine, policy))
    if policy.require_cmk:
        configured.append(AzureRule(
            f'azure.{engine.name}.customer-managed-key-required', engine.service, Level.REVIEW, (engine.kind,),
            RuleText(f'{engine.title} Flexible Server uses service-managed encryption',
                     'The profile requires customer control of the at-rest encryption key.',
                     'Use the approved Azure Key Vault encryption configuration.', (_REFERENCE,)), partial(_cmk, engine)))
    if policy.minimum_backup_days is not None:
        configured.append(AzureRule(
            f'azure.{engine.name}.backup-retention-below-profile', engine.service, Level.WARNING, (engine.kind,),
            RuleText(f'{engine.title} Flexible Server backup retention is below the profile',
                     'Short retention can prevent recovery to a required point in time.',
                     'Increase backup retention to the profile threshold.', (_REFERENCE,)),
            partial(_retention, engine, policy.minimum_backup_days)))
    if policy.require_geo_redundant_backup:
        configured.append(AzureRule(
            f'azure.{engine.name}.geo-redundant-backup-required', engine.service, Level.WARNING, (engine.kind,),
            RuleText(f'{engine.title} Flexible Server geo-redundant backup is disabled',
                     'A regional outage can reduce recovery options.',
                     'Use geo-redundant backup on eligible servers covered by the profile.', (_REFERENCE,)),
            partial(_geo_backup, engine)))
    return tuple(configured)


def _network_rules(engine: Engine, policy: PosturePolicy) -> Iterable[AzureRule]:
    for mode, suffix, title in (
        (FirewallMode.WIDE, 'broad-public-firewall-range', 'admits a broad public IPv4 range'),
        (FirewallMode.AZURE_SERVICES, 'azure-services-firewall-exception', 'permits the Azure-services exception'),
    ):
        yield AzureRule(
            f'azure.{engine.name}.{suffix}', engine.service, Level.WARNING, (engine.kind,),
            RuleText(f'{engine.title} Flexible Server {title}',
                     'The firewall lets additional sources reach the server authentication boundary.',
                     'Use approved narrow source ranges or private access.', (_REFERENCE,)),
            partial(_firewall, engine, policy.broad_ipv4_minimum, mode))
    if policy.require_delegated_private_mode:
        yield AzureRule(
            f'azure.{engine.name}.delegated-private-mode-required', engine.service, Level.WARNING, (engine.kind,),
            RuleText(f'{engine.title} Flexible Server uses public access',
                     'Public access admits traffic through the public database service.',
                     'Use an approved delegated private subnet on eligible servers.', (_REFERENCE,)),
            partial(_private_mode, engine))
