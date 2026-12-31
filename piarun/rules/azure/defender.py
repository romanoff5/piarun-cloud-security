"""Defender for Cloud subscription pricing and dated assessment observations."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import partial
import re

from piarun.model import CheckedItem, Inventory, Level, Outcome, Resource, RuleText
from piarun.rules.azure._rule import AzureRule, arm_id, boolean, enum, field, item, object_id, observed


_PRICING = 'securitycenter.pricings'
_ASSESSMENTS = 'securitycenter.assessments'
_DOCS = 'https://learn.microsoft.com/en-us/rest/api/defenderforcloud/'
_ISO = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})')


@dataclass(frozen=True, slots=True)
class AssessmentPolicy:
    ids: frozenset[str]
    as_of: datetime
    max_age: timedelta

    def __post_init__(self) -> None:
        if self.as_of.utcoffset() is None or self.max_age <= timedelta(0):
            raise ValueError('Assessment freshness requires an aware reference time and positive age')


@dataclass(frozen=True, slots=True)
class DefenderPolicy:
    required_pricing_ids: frozenset[str] = frozenset()
    assessments: AssessmentPolicy | None = None


def _selected(identity: str, selected: frozenset[str]) -> bool:
    return any(identity.casefold() == candidate.casefold() for candidate in selected)


def _pricing(policy: DefenderPolicy, resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    tier = enum(field(resource, 'properties.pricingTier'), 'Free', 'Standard')
    deprecated = boolean(field(resource, 'properties.deprecated'))
    expected_prefix = f'/subscriptions/{resource.ref.place.account}/providers/microsoft.security/pricings/'.casefold()
    if not _selected(resource.ref.id, policy.required_pricing_ids) or deprecated is True:
        outcome = Outcome.NOT_APPLICABLE
    elif resource.ref.id.casefold().rsplit('/', 1)[0] + '/' != expected_prefix:
        outcome = Outcome.UNKNOWN
    else:
        outcome = observed(tier == 'Standard' if tier else None)
    yield item(resource, _PRICING, outcome, {'pricingTier': tier, 'deprecated': deprecated,
                                            'subPlan': object_id(field(resource, 'properties.subPlan')),
                                            'inheritedFrom': arm_id(field(resource, 'properties.inheritedFrom'))})


def _timestamp(value: object) -> datetime | None:
    if not isinstance(value, str) or not _ISO.fullmatch(value):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _freshness(policy: AssessmentPolicy, resource: Resource) -> tuple[str | None, bool]:
    changed = field(resource, 'properties.status.statusChangeDate')
    raw = changed if changed is not None else field(resource, 'properties.status.firstEvaluationDate')
    checked = _timestamp(raw)
    if checked is None:
        return None, False
    age = policy.as_of - checked
    return raw, timedelta(0) <= age <= policy.max_age


def _assessment(policy: AssessmentPolicy, resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    status = enum(field(resource, 'properties.status.code'), 'Healthy', 'Unhealthy', 'NotApplicable')
    source = enum(field(resource, 'properties.resourceDetails.source'), 'Azure')
    target = arm_id(field(resource, 'properties.resourceDetails.id'))
    observed_at, fresh = _freshness(policy, resource)
    scope_matches = _verified_target(resource, target)
    evidence = {'status': status, 'source': source, 'targetId': target, 'observedAt': observed_at, 'fresh': fresh,
                'cause': object_id(field(resource, 'properties.status.cause')), 'targetVerified': scope_matches}
    yield item(resource, _ASSESSMENTS, _assessment_outcome(policy, resource, evidence), evidence)


def _verified_target(resource: Resource, target: str | None) -> bool:
    if target is None:
        return False
    scope = f'/subscriptions/{resource.ref.place.account}'.casefold()
    parent, separator, _ = resource.ref.id.casefold().rpartition('/providers/microsoft.security/assessments/')
    return bool(separator and target.casefold() == parent and (parent == scope or parent.startswith(scope + '/')))


def _assessment_outcome(policy: AssessmentPolicy, resource: Resource, evidence: dict) -> Outcome:
    if not _selected(resource.ref.id, policy.ids):
        return Outcome.NOT_APPLICABLE
    if evidence['source'] != 'Azure' or not evidence['targetVerified'] or not evidence['fresh']:
        return Outcome.UNKNOWN
    if evidence['status'] == 'NotApplicable':
        return Outcome.NOT_APPLICABLE
    return observed(evidence['status'] == 'Healthy' if evidence['status'] else None)


def rules(policy: DefenderPolicy) -> tuple[AzureRule, ...]:
    configured = []
    if policy.required_pricing_ids:
        configured.append(AzureRule(
            'azure.defender.pricing-plan-required', 'securitycenter', Level.WARNING, ('defender_pricing',),
            RuleText('Required Defender subscription plan uses Free pricing',
                     'The selected paid plan features are unavailable at this pricing level.',
                     'Verify eligibility and enable the required subscription plan.', (_DOCS + 'pricings/list',)),
            partial(_pricing, policy)))
    if policy.assessments:
        configured.append(AzureRule(
            'azure.defender.scoped-assessment-unhealthy', 'securitycenter', Level.REVIEW, ('defender_assessment',),
            RuleText('Recent Defender assessment reports an unhealthy resource',
                     'The scoped provider assessment warrants review.',
                     'Review the affected resource and its Defender assessment.', (_DOCS + 'assessments/list',)),
            partial(_assessment, policy.assessments)))
    return tuple(configured)
