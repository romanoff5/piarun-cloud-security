"""Activity Log alert conditions, target references and legacy retention."""

from collections.abc import Iterable
from dataclasses import dataclass
from functools import partial

from piarun.model import CheckedItem, Evidence, Inventory, Level, Outcome, Place, Resource, RuleText
from piarun.rules import Rule
from piarun.rules.azure._rule import AzureRule, arm_id, boolean, field, item, nested, object_id, observed, sequence


_SERVICE = 'loggingmonitoring'
_ALERTS = f'{_SERVICE}.activity_log_alerts'
_PROFILES = f'{_SERVICE}.log_profiles'
_ALERT_REF = 'https://learn.microsoft.com/en-us/rest/api/monitor/activity-log-alerts/list-by-subscription-id'
_LOG_REF = 'https://learn.microsoft.com/en-us/rest/api/monitor/log-profiles/list'


@dataclass(frozen=True, slots=True)
class AlertRequirement:
    scope: str
    category: str
    operation: str

    def __post_init__(self) -> None:
        if not arm_id(self.scope) or not object_id(self.category) or not object_id(self.operation):
            raise ValueError('Activity Log requirement needs a valid scope, category and operation')

    def key(self) -> str:
        return '|'.join(value.casefold() for value in (self.scope, self.category, self.operation))


@dataclass(frozen=True, slots=True)
class MonitorPolicy:
    activity_alerts: tuple[AlertRequirement, ...] = ()
    legacy_minimum_retention_days: int | None = None

    def __post_init__(self) -> None:
        days = self.legacy_minimum_retention_days
        if days is not None and (type(days) is not int or days < 1):
            raise ValueError('Legacy log retention minimum must be a positive number of days')
        keys = tuple(requirement.key() for requirement in self.activity_alerts)
        if len(set(keys)) != len(keys):
            raise ValueError('Activity Log requirement repeated')


@dataclass(frozen=True, slots=True)
class _ActivityRule:
    requirements: tuple[AlertRequirement, ...]
    id = 'azure.monitor.required-activity-log-alert'
    service = _SERVICE
    level = Level.WARNING
    kinds = ()
    text = RuleText('Required Activity Log alert has no confirmed match',
                    'Unmonitored administrative events can escape review.',
                    'Configure an enabled alert covering the required scope, category and operation.', (_ALERT_REF,))

    def decide(self, subject: Place | Resource, inventory: Inventory) -> Iterable[CheckedItem]:
        if not isinstance(subject, Place):
            return
        alerts = tuple(alert for alert in inventory.of_kind(self.service, ('activity_log_alert',))
                       if alert.ref.place.account == subject.account)
        unread = any(gap.place.account == subject.account and gap.operation in (None, _ALERTS)
                     for gap in inventory.gaps_of(_SERVICE))
        subscription = f'/subscriptions/{subject.account}'.casefold()
        for requirement in self.requirements:
            if _covers(subscription, requirement.scope):
                yield _activity_item(subject, requirement, alerts, unread)


def _activity_item(subject: Place, requirement: AlertRequirement,
                   alerts: tuple[Resource, ...], unread: bool) -> CheckedItem:
    evaluated = tuple((alert, _matches(alert, requirement)) for alert in alerts)
    matches = tuple(alert.ref.id for alert, result in evaluated if result is True)
    undecided = tuple(alert.ref.id for alert, result in evaluated if result is None)
    if matches:
        outcome = Outcome.SECURE
    else:
        outcome = observed(None if unread or undecided else False)
    evidence = {'requiredScope': requirement.scope, 'category': requirement.category, 'operation': requirement.operation,
                'matchingAlertIds': matches, 'unresolvedAlertIds': undecided, 'alertInventoryRead': not unread}
    return CheckedItem(subject, outcome, Evidence(evidence, _ALERTS), key=requirement.key())


def _covers(ancestor: str, descendant: str) -> bool:
    return descendant.casefold() == ancestor.casefold() or descendant.casefold().startswith(ancestor.casefold() + '/')


def _matches(alert: Resource, requirement: AlertRequirement) -> bool | None:
    active = boolean(field(alert, 'properties.enabled'))
    scopes = sequence(field(alert, 'properties.scopes'), arm_id)
    conditions = field(alert, 'properties.condition.allOf')
    if active is False or (scopes is not None and not any(_covers(scope, requirement.scope) for scope in scopes)):
        return False
    if active is None or scopes is None or not isinstance(conditions, tuple) or not conditions:
        return None
    expected = {'category': requirement.category.casefold(), 'operationname': requirement.operation.casefold()}
    return _conditions(conditions, expected)


def _conditions(conditions: tuple, expected: dict) -> bool | None:
    decisions = tuple(_clause(clause, expected) for clause in conditions)
    if False in decisions:
        return False
    return None if None in decisions else True


def _clause(clause: object, expected: dict) -> bool | None:
    alternatives = nested(clause, 'anyOf')
    if alternatives is None:
        return _leaf(clause, expected)
    if not isinstance(alternatives, tuple) or not alternatives or nested(clause, 'field') is not None:
        return None
    results = tuple(_leaf(alternative, expected) for alternative in alternatives)
    return True if True in results else None if None in results else False


def _leaf(clause: object, expected: dict) -> bool | None:
    name = object_id(nested(clause, 'field'))
    desired = expected.get(name.casefold()) if name else None
    equals = object_id(nested(clause, 'equals'))
    raw_list = nested(clause, 'containsAny')
    if desired is None or (equals is not None and raw_list is not None):
        return None
    if equals is not None:
        return equals.casefold() == desired
    choices = sequence(raw_list, object_id)
    return any(choice.casefold() == desired for choice in choices) if choices else None


def _notification(alert: Resource, _: Inventory) -> Iterable[CheckedItem]:
    active = boolean(field(alert, 'properties.enabled'))
    groups = sequence(field(alert, 'properties.actions.actionGroups'), _action_group_id)
    outcome = observed(bool(groups) if active and groups is not None else None)
    if active is False:
        outcome = Outcome.NOT_APPLICABLE
    yield item(alert, _ALERTS, outcome, {'enabled': active, 'actionGroupIds': groups})


def _action_group_id(entry: object) -> str | None:
    identity = arm_id(nested(entry, 'actionGroupId'))
    if identity and identity.casefold().split('/')[-4:-1] == ['providers', 'microsoft.insights', 'actiongroups']:
        return identity
    return None


def _retention(minimum: int, profile: Resource, _: Inventory) -> Iterable[CheckedItem]:
    storage = arm_id(field(profile, 'properties.storageAccountId'))
    bus = arm_id(field(profile, 'properties.serviceBusRuleId'))
    enabled = boolean(field(profile, 'properties.retentionPolicy.enabled'))
    value = field(profile, 'properties.retentionPolicy.days')
    days = value if type(value) is int and value > 0 else None
    outcome = observed(days >= minimum if enabled and days is not None and (storage or bus) else None)
    if enabled is False:
        outcome = Outcome.INSECURE
    yield item(profile, _PROFILES, outcome, {'retentionEnabled': enabled, 'retentionDays': days,
                                            'requiredMinimumDays': minimum, 'storageAccountId': storage,
                                            'serviceBusRuleId': bus,
                                            'categories': sequence(field(profile, 'properties.categories'), object_id),
                                            'locations': sequence(field(profile, 'properties.locations'), object_id)})


def rules(policy: MonitorPolicy) -> tuple[Rule, ...]:
    configured: list[Rule] = [
        AzureRule('azure.monitor.activity-log-alert-target-missing', _SERVICE, Level.WARNING, ('activity_log_alert',),
                  RuleText('Enabled Activity Log alert has no action group reference',
                           'The alert has no configured action group for notifications.',
                           'Attach an approved action group and verify its recipients separately.', (_ALERT_REF,)),
                  _notification),
    ]
    if policy.activity_alerts:
        configured.append(_ActivityRule(policy.activity_alerts))
    if policy.legacy_minimum_retention_days is not None:
        configured.append(AzureRule(
            'azure.monitor.legacy-log-profile-retention-below-profile', _SERVICE, Level.REVIEW, ('activity_log_profile',),
            RuleText('Legacy Activity Log profile has insufficient retention configured',
                     'Review retention of data associated with the observably configured legacy export.',
                     'Review preservation requirements and move to supported diagnostic exports.', (_LOG_REF,)),
            partial(_retention, policy.legacy_minimum_retention_days)))
    return tuple(configured)
