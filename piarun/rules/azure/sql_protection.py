"""SQL audit and stable workload protection policy status."""

from collections.abc import Iterable
from functools import partial
import re

from piarun.model import CheckedItem, Inventory, Level, Outcome, Resource, RuleText
from piarun.rules.azure._rule import AzureRule, at_id, boolean, children, enum, field, item, observed
from piarun.rules.azure.sql import system_database


_AUDIT_REF = ('https://github.com/Azure/azure-rest-api-specs/blob/main/specification/sql/resource-manager/'
              'Microsoft.Sql/SQL/stable/2023-08-01/BlobAuditing.json')
_DATABASE_REF = 'https://learn.microsoft.com/en-us/azure/role-based-access-control/permissions/databases'
_STORAGE_ENDPOINT = re.compile(r'https://([a-z0-9]{3,24}\.blob\.core\.windows\.net)/?')


def _auditing(database: bool, subject: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    scope = 'database' if database else 'server'
    operation = f'sqldatabase.{scope}_auditing'
    current = _audit_evidence(subject, f'sql_{scope}_auditing', inventory)
    inherited = _inherited_audit(subject, inventory) if database else None
    outcome = _audit_outcome(current, inherited, database)
    if database and system_database(subject):
        outcome = Outcome.NOT_APPLICABLE
    yield item(subject, operation, outcome, {'policy': current, 'serverPolicy': inherited})


def _audit_evidence(subject: Resource, kind: str, inventory: Inventory) -> dict | None:
    policies = tuple(children(inventory, subject, kind))
    if len(policies) != 1:
        return None
    policy = policies[0]
    endpoint = field(policy, 'properties.storageEndpoint')
    destination = _STORAGE_ENDPOINT.fullmatch(endpoint) if isinstance(endpoint, str) else None
    days = field(policy, 'properties.retentionDays')
    return {'id': policy.ref.id, 'state': enum(field(policy, 'properties.state'), 'Enabled', 'Disabled'),
            'monitorTargetEnabled': boolean(field(policy, 'properties.isAzureMonitorTargetEnabled')),
            'storageEndpointHost': destination.group(1) if destination else None,
            'retentionDays': days if type(days) is int and days >= 0 else None}


def _inherited_audit(database: Resource, inventory: Inventory) -> dict | None:
    within = database.ref.within
    server_id = within[-1] if within[-2:-1] == ('sql_server',) else None
    server = at_id(inventory, database, 'sql_server', server_id)
    return _audit_evidence(server, 'sql_server_auditing', inventory) if server else None


def _enabled(policy: dict | None) -> bool:
    return bool(policy and policy['state'] == 'Enabled' and
                (policy['monitorTargetEnabled'] is True or policy['storageEndpointHost']))


def _disabled(policy: dict | None) -> bool:
    return bool(policy and policy['state'] == 'Disabled')


def _audit_outcome(current: dict | None, inherited: dict | None, database: bool) -> Outcome:
    if _enabled(current) or _enabled(inherited):
        return Outcome.SECURE
    if _disabled(current) and (not database or _disabled(inherited)):
        return Outcome.INSECURE
    return Outcome.UNKNOWN


def _protection(operation: str, kind: str, subject: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    policies = tuple(children(inventory, subject, kind))
    states = tuple({'id': policy.ref.id, 'state': enum(field(policy, 'properties.state'), 'Enabled', 'Disabled')}
                   for policy in policies)
    state = states[0]['state'] if len(states) == 1 else None
    outcome = observed(state == 'Enabled' if state else None)
    if subject.ref.kind == 'sql_database' and system_database(subject):
        outcome = Outcome.NOT_APPLICABLE
    yield item(subject, operation, outcome, {'policies': states, 'state': state})


def rules() -> tuple[AzureRule, ...]:
    configured = []
    for scope in ('server', 'database'):
        subject = (f'sql_{scope}',)
        configured.append(AzureRule(
            f'azure.sql.{scope}-audit-disabled', 'sqldatabase', Level.WARNING, subject,
            RuleText(f'SQL {scope} lacks an enabled audit policy',
                     'Missing audit configuration limits reconstruction of database activity.',
                     'Enable auditing and configure an approved destination.', (_AUDIT_REF,)),
            partial(_auditing, scope == 'database')))
        for suffix, label in (('threat_protection', 'Advanced Threat Protection'),
                               ('express_assessment', 'express vulnerability assessment')):
            name = f'{scope}_{suffix}'
            configured.append(AzureRule(
                f'azure.sql.{name.replace("_", "-")}-disabled', 'sqldatabase', Level.WARNING, subject,
                RuleText(f'SQL {scope} {label} is disabled',
                         f'The observed {label} endpoint has the feature switched off.',
                         'Enable the feature for the scoped SQL resource when required.', (_DATABASE_REF,)),
                partial(_protection, f'sqldatabase.{name}', f'sql_{name}')))
    return tuple(configured)
