"""Evaluate required deny binding scope and fail-closed declarations independently."""

from __future__ import annotations

from collections.abc import Callable, Mapping

from piarun.model import Inventory, Outcome, Place, Resource
from piarun.rules.kubernetes.admission_bindings import (
    ObservedPolicy, ValidationScope, observed_policy, request_evidence, validation_scope,
)
from piarun.rules.kubernetes.cluster_evidence import POLICY, observations, server_version, verified_list
from piarun.rules.kubernetes.cluster_profile import ValidatingPolicy
from piarun.rules.kubernetes.label_evidence import UncoveredLabels
from piarun.rules.kubernetes.workload_evidence import (
    ABSENT, Decision, Unobserved, decision, field, inapplicable, minor_version, unknown,
)
from piarun.rules.kubernetes.workload_profile import SUPPORTED_MINORS


def _policy_presence(subject: Place, inventory: Inventory, policy: ValidatingPolicy, *,
                     require_scope: bool) -> Decision | None:
    if policy.targets is None:
        return unknown('ValidationProfileUnavailable', effectiveAdmission='unknown')
    if not policy.targets:
        return inapplicable('NoRequiredValidatingPolicies', effectiveAdmission='unknown')
    names = {resource.ref.id for resource in inventory.of_kind('admission', (POLICY,)) if resource.ref.place == subject}
    missing = tuple({'policy': target.policy, 'request': request_evidence(target.request)}
                    for target in policy.targets if target.policy not in names)
    if not missing:
        return None
    complete = verified_list(subject, inventory, POLICY)
    evidence = {'unobservedTargets': missing, 'policyListComplete': complete, 'effectiveAdmission': 'unknown'}
    if require_scope and complete:
        return decision(False, reason='RequiredPolicyAbsent', **evidence)
    return unknown('RequiredPolicyUnavailable', **evidence)


def _deny_scope(scope: ValidationScope) -> Decision:
    if scope.policy_matches is False:
        return decision(False, reason='PolicyDoesNotCoverRequest')
    if scope.policy_matches is None:
        return unknown('PolicyMatchUnresolved')
    if any(record.status == 'Deny' for record in scope.bindings):
        return decision(True)
    if not scope.bindings_complete or any(record.status == 'Unknown' for record in scope.bindings):
        return unknown('DenyBindingScopeUnresolved')
    return decision(False, reason='NoCoveringDenyBinding')


def _fail_closed(scope: ValidationScope) -> Decision:
    deny = tuple(record for record in scope.bindings if record.status == 'Deny')
    if any(record.evidence['parameterHandling'] == 'Allow' for record in deny):
        return decision(False, reason='MissingParameterAllowed')
    if not deny or not scope.bindings_complete or any(record.status == 'Unknown' for record in scope.bindings):
        return unknown('FailClosedBindingEvidenceUnavailable')
    return decision(True)


def _assess_targets(observed: ObservedPolicy, inventory: Inventory, policy: ValidatingPolicy,
                    check: Callable[[ValidationScope], Decision], **evidence: object) -> Decision:
    results, violations, unresolved = [], [], []
    for target in policy.targets or ():
        if target.policy != observed.object.ref.id:
            continue
        request = request_evidence(target.request)
        try:
            scope = validation_scope(observed, inventory, target.request, policy.parameter_kinds)
            result = check(scope)
            row = {'request': request, **scope.evidence(), **result.values}
        except UncoveredLabels as error:
            result = unknown(str(error), uncoveredLabelKeys=error.keys)
            row = {'request': request, **result.values}
        except Unobserved as error:
            result = unknown(str(error))
            row = {'request': request, **result.values}
        results.append({**row, 'outcome': result.outcome.value})
        if result.outcome is Outcome.INSECURE:
            violations.append(row)
        if result.outcome is Outcome.UNKNOWN:
            unresolved.append(row)
    return observations(tuple(violations), tuple(unresolved), targets=tuple(results), **evidence)


def _policy_evidence(observed: ObservedPolicy) -> dict:
    return {'policyName': observed.object.ref.id, 'effectiveAdmission': 'unknown',
            'matchConstraints': observed.spec.get('matchConstraints', ABSENT),
            'matchConditionsPresent': observed.spec.get('matchConditionsPresent', ABSENT),
            'paramKind': observed.spec.get('paramKind', ABSENT)}


def deny_scope(subject: Resource | Place, inventory: Inventory, policy: ValidatingPolicy) -> Decision | None:
    if isinstance(subject, Place):
        return _policy_presence(subject, inventory, policy, require_scope=True)
    if not any(target.policy == subject.ref.id for target in policy.targets or ()):
        return None
    observed = observed_policy(subject, inventory)
    return _assess_targets(observed, inventory, policy, _deny_scope, **_policy_evidence(observed))


def failure_handling(subject: Resource | Place, inventory: Inventory, policy: ValidatingPolicy) -> Decision | None:
    if isinstance(subject, Place):
        return _policy_presence(subject, inventory, policy, require_scope=False)
    if not any(target.policy == subject.ref.id for target in policy.targets or ()):
        return None
    observed = observed_policy(subject, inventory)
    declared = field(observed.spec, 'failurePolicy', str)
    version = server_version(subject.ref.place, inventory)
    effective = 'Fail' if declared is ABSENT and minor_version(version) in SUPPORTED_MINORS else declared
    evidence = {**_policy_evidence(observed), 'failurePolicy': declared, 'effectiveFailurePolicy': effective,
                'serverVersion': version}
    if effective == 'Ignore':
        return decision(False, reason='AdmissionErrorsIgnored', **evidence)
    if effective != 'Fail':
        return unknown('FailurePolicyUnavailable', **evidence)
    return _assess_targets(observed, inventory, policy, _fail_closed, **evidence)
