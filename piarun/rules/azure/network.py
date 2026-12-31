"""Network rules about retained configuration and exact resource attachments."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from functools import partial

from piarun.model import CheckedItem, Inventory, Level, Outcome, Resource, RuleText
from piarun.rules.azure._nsg_selectors import Coverage, PacketScope, requested_ports
from piarun.rules.azure._rule import (
    AzureRule, arm_id, boolean, children, enum, field, item, nested, observed, operation_unread, related, sequence,
)


_RULES = 'network.security_rules'
_NSGS = 'network.network_security_groups'
_FLOW = 'network.flow_logs'
_RULE_REF = 'https://learn.microsoft.com/en-us/rest/api/virtualnetwork/security-rules/list'
_FLOW_REF = 'https://learn.microsoft.com/en-us/azure/network-watcher/vnet-flow-logs-overview'


@dataclass(frozen=True, slots=True)
class NetworkPolicy:
    tcp_admin_ports: frozenset[int] = frozenset({22, 3389})
    udp_admin_ports: frozenset[int] = frozenset()
    required_vnet_flow_log_ids: frozenset[str] = frozenset()


@dataclass(frozen=True, slots=True)
class _Rule:
    id: str
    direction: str | None
    access: str | None
    priority: int | None
    scope: PacketScope

    @classmethod
    def from_resource(cls, resource: Resource) -> '_Rule':
        values = field(resource, 'properties')
        values = values if isinstance(values, Mapping) else {}
        priority = values.get('priority')
        valid = type(priority) is int and 100 <= priority <= 4096
        return cls(resource.ref.id, enum(values.get('direction'), 'Inbound', 'Outbound'),
                   enum(values.get('access'), 'Allow', 'Deny'), priority if valid else None,
                   PacketScope.from_rule(values))


def _reference_ids(resource: Resource, name: str) -> tuple | None:
    return sequence(field(resource, 'properties.' + name), lambda entry: arm_id(nested(entry, 'id')))


def _nsg_rules(resource: Resource, inventory: Inventory) -> tuple[_Rule, ...] | None:
    entries = tuple(_Rule.from_resource(child) for child in children(inventory, resource, 'security_rule'))
    references = _reference_ids(resource, 'securityRules')
    expected = frozenset(identity.casefold() for identity in references or ())
    actual = frozenset(entry.id.casefold() for entry in entries)
    if expected - actual or operation_unread(inventory, resource, _RULES, resource.ref.id):
        return None
    return entries


def _remote_scope(rule: _Rule, protocol: str, ports: frozenset[int]) -> PacketScope | Outcome:
    scope = rule.scope
    if scope.protocol is not None and scope.protocol not in (protocol, '*'):
        return Outcome.NOT_APPLICABLE
    overlap = requested_ports(scope, ports)
    if overlap == ():
        return Outcome.SECURE
    if not scope.ready():
        return Outcome.UNKNOWN
    return replace(scope, protocol=protocol, sources=scope.public_only(), destination_ports=overlap)


def _broad_scope(rule: _Rule) -> PacketScope | Outcome:
    scope = rule.scope
    if scope.protocol not in (None, '*'):
        return Outcome.NOT_APPLICABLE
    if not scope.ready():
        return Outcome.UNKNOWN
    return replace(scope, sources=scope.public_only())


def _earlier_outcome(entries: tuple[_Rule, ...], rule: _Rule, candidate: PacketScope) -> tuple[Outcome, str | None]:
    prior = tuple((entry, entry.scope.against(candidate)) for entry in entries if _potentially_prior(entry, rule))
    covering = tuple(entry for entry, coverage in prior if _covers_before(entry, rule, coverage))
    if covering:
        deny = min(covering, key=lambda entry: (entry.priority, entry.id))
        if not any(_could_allow_before(entry, deny, coverage) for entry, coverage in prior):
            return Outcome.SECURE, deny.id
    overlap = any(coverage is not Coverage.DISJOINT for _, coverage in prior)
    return (Outcome.UNKNOWN if overlap else Outcome.INSECURE), None


def _potentially_prior(entry: _Rule, rule: _Rule) -> bool:
    return (entry.id != rule.id and entry.direction != 'Outbound'
            and (entry.priority is None or entry.priority <= rule.priority))


def _could_allow_before(entry: _Rule, deny: _Rule, coverage: Coverage) -> bool:
    return (entry.access != 'Deny' and coverage is not Coverage.DISJOINT
            and (entry.priority is None or entry.priority <= deny.priority))


def _covers_before(preceding: _Rule, rule: _Rule, coverage: Coverage) -> bool:
    return (coverage is Coverage.COVERS and preceding.direction == 'Inbound' and preceding.access == 'Deny'
            and preceding.priority is not None and preceding.priority < rule.priority)


def _admission(rule: _Rule, scope: PacketScope | Outcome, entries: tuple[_Rule, ...]) -> tuple[Outcome, str | None]:
    if rule.direction == 'Outbound' or rule.access == 'Deny':
        return Outcome.NOT_APPLICABLE, None
    if isinstance(scope, Outcome):
        return scope, None
    if not scope.sources or not scope.address_families_overlap():
        return Outcome.SECURE, None
    if rule.priority is None or rule.direction is None or rule.access is None:
        return Outcome.UNKNOWN, None
    return _earlier_outcome(entries, rule, scope)


def _nsg(selector, resource: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    attachments = {key: _reference_ids(resource, key) for key in ('subnets', 'networkInterfaces')}
    if all(value == () for value in attachments.values()):
        yield item(resource, _NSGS, Outcome.NOT_APPLICABLE, attachments)
        return
    entries = _nsg_rules(resource, inventory)
    if entries is None or not any(attachments.values()):
        yield item(resource, _RULES, Outcome.UNKNOWN, {**attachments, 'childListComplete': entries is not None})
        return
    for rule in entries:
        outcome, shadow = _admission(rule, selector(rule), entries)
        yield item(resource, _RULES, outcome, {**attachments, **rule.scope.evidence(), 'ruleId': rule.id,
                                               'direction': rule.direction, 'access': rule.access,
                                               'priority': rule.priority, 'shadowingDenyId': shadow}, key=rule.id)


def _flow_logs(policy: NetworkPolicy, resource: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    required = any(resource.ref.id.casefold() == identity.casefold() for identity in policy.required_vnet_flow_log_ids)
    records = tuple(_flow_evidence(entry) for entry in related(inventory, resource, 'flow_log'))
    matching = tuple(entry for entry in records
                     if (entry['targetResourceId'] or '').casefold() == resource.ref.id.casefold())
    unread = (operation_unread(inventory, resource, _FLOW) or
              operation_unread(inventory, resource, 'network.network_watchers') or
              any(entry['targetResourceId'] is None for entry in records))
    outcome = _flow_outcome(required, matching, unread)
    yield item(resource, _FLOW, outcome, {'requiredTargetId': resource.ref.id, 'flowLogs': matching})


def _flow_outcome(required: bool, matching: tuple[dict, ...], unread: bool) -> Outcome:
    if not required:
        return Outcome.NOT_APPLICABLE
    if any(entry['enabled'] is True for entry in matching):
        return Outcome.SECURE
    return observed(None if unread or any(entry['enabled'] is None for entry in matching) else False)


def _flow_evidence(resource: Resource) -> dict:
    return {'id': resource.ref.id, 'targetResourceId': arm_id(field(resource, 'properties.targetResourceId')),
            'storageId': arm_id(field(resource, 'properties.storageId')),
            'enabled': boolean(field(resource, 'properties.enabled'))}


def rules(policy: NetworkPolicy) -> tuple[AzureRule, ...]:
    kind = ('network_security_group',)
    configured = [
        AzureRule('azure.network.public-broad-nsg-rule', 'network', Level.WARNING, kind,
                  RuleText('Attached NSG admits public inbound traffic across protocols',
                           'A configured allow rule can expose multiple protocols to public sources.',
                           'Limit inbound traffic to the necessary protocols and source addresses.', (_RULE_REF,)),
                  partial(_nsg, _broad_scope)),
    ]
    for protocol, ports in (('Tcp', policy.tcp_admin_ports), ('Udp', policy.udp_admin_ports)):
        if ports:
            selector = partial(_remote_scope, protocol=protocol, ports=ports)
            configured.append(AzureRule(
                f'azure.network.public-nsg-admin-{protocol.lower()}', 'network', Level.WARNING, kind,
                RuleText(f'Attached NSG admits public inbound {protocol.upper()} administration',
                         'Public source addresses can match an allow rule on an administration port.',
                         'Limit administrative access to approved private paths and source addresses.', (_RULE_REF,)),
                partial(_nsg, selector)))
    if policy.required_vnet_flow_log_ids:
        configured.append(AzureRule(
            'azure.network.required-vnet-flow-log', 'network', Level.WARNING, ('virtual_network',),
            RuleText('Required VNet flow log is not enabled',
                     'Missing configured flow logs can limit network investigation.',
                     'Enable a flow log targeting the required VNet.', (_FLOW_REF,)), partial(_flow_logs, policy)))
    return tuple(configured)
