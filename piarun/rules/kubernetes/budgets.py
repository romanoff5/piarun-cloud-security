"""Check declared CPU/memory requests and memory limits under the selected workload profile."""

from __future__ import annotations

from decimal import Decimal
import re

from piarun.model import Outcome
from piarun.rules.kubernetes.workload_evidence import (
    ABSENT, Decision, Observation, document, field, inapplicable, unknown,
)
from piarun.rules.kubernetes.workload_profile import SUPPORTED_MINORS


_QUANTITY = re.compile(
    r'(?P<number>[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+))'
    r'(?P<unit>[eE][+-]?[0-9]+|[numkMGTPE]|[KMGTPE]i)?'
)
_DECIMAL_POWER = {'n': -9, 'u': -6, 'm': -3, '': 0, 'k': 3, 'M': 6, 'G': 9, 'T': 12, 'P': 15, 'E': 18}
_BINARY_POWER = {f'{name}i': index * 10 for index, name in enumerate('KMGTPE', start=1)}


def requests(observed: Observation) -> Decision:
    if observed.category == 'initContainers':
        policy = field(observed.container, 'restartPolicy', str)
        if policy is ABSENT:
            return inapplicable('FiniteInitContainer')
        if policy != 'Always':
            return unknown('InitContainerRestartPolicyUnverified')
    return _budgets(observed, 'requests', ('cpu', 'memory'))


def memory_limit(observed: Observation) -> Decision:
    return _budgets(observed, 'limits', ('memory',))


def _budgets(observed: Observation, kind: str, resources: tuple[str, ...]) -> Decision:
    if observed.category == 'ephemeralContainers':
        return inapplicable('EphemeralContainerResourcesUnsupported')
    checks = {name: _budget(observed, kind, name) for name in resources}
    outcomes = {status for status, _ in checks.values()}
    values = {name: evidence for name, (_, evidence) in checks.items()}
    for outcome in (Outcome.INSECURE, Outcome.UNKNOWN, Outcome.SECURE):
        if outcome in outcomes:
            return Decision(outcome, values)
    raise AssertionError('The budget rule requires at least one resource.')


def _budget(observed: Observation, kind: str, name: str) -> tuple[Outcome, dict]:
    value = _declared(observed.container, kind, name)
    source = 'container'
    if value is ABSENT and observed.profile.pod_budgets is not False:
        if observed.profile.pod_budgets is None or observed.server_minor not in SUPPORTED_MINORS:
            return Outcome.UNKNOWN, {'reason': 'PodBudgetAvailabilityUnverified', 'quantity': ABSENT}
        value = _declared(observed.pod, kind, name)
        source = 'pod'
    if value is ABSENT:
        return Outcome.INSECURE, {'scope': source, 'quantity': ABSENT}
    amount = _quantity(value)
    if amount is None:
        return Outcome.UNKNOWN, {'scope': source, 'reason': 'InvalidQuantity'}
    accepted = amount >= Decimal('0.001') if name == 'cpu' else amount > 0
    return (Outcome.SECURE if accepted else Outcome.INSECURE), {'scope': source, 'quantity': value}


def _declared(spec, kind: str, name: str) -> object:
    resources = document(spec.get('resources', ABSENT))
    return field(document(resources.get(kind, ABSENT)), name, str)


def _quantity(value: str) -> Decimal | None:
    match = _QUANTITY.fullmatch(value) if len(value) <= 64 else None
    if match is None:
        return None
    amount, unit = Decimal(match['number']), match['unit'] or ''
    if unit in _BINARY_POWER:
        return amount * (2 ** _BINARY_POWER[unit])
    if unit in _DECIMAL_POWER:
        return amount.scaleb(_DECIMAL_POWER[unit])
    power = int(unit[1:])
    return amount.scaleb(power) if -63 <= power <= 63 else None
