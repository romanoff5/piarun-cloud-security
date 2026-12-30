"""Relate projected validating admission policies, bindings and required scopes."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from piarun.model import Inventory, Resource
from piarun.rules.kubernetes.admission_matching import match_request
from piarun.rules.kubernetes.admission_parameters import parameter_handling
from piarun.rules.kubernetes.cluster_evidence import BINDING, namespace_labels, projected_spec, verified_list
from piarun.rules.kubernetes.label_evidence import LabelEvidence, UncoveredLabels
from piarun.rules.kubernetes.cluster_profile import AdmissionRequest, ParameterKind
from piarun.rules.kubernetes.workload_evidence import ABSENT, Unobserved, field, names


@dataclass(frozen=True, slots=True)
class BindingObservation:
    status: str
    evidence: Mapping


@dataclass(frozen=True, slots=True)
class ObservedPolicy:
    object: Resource
    spec: Mapping
    bindings: tuple[Resource, ...]
    bindings_complete: bool


def observed_policy(resource: Resource, inventory: Inventory) -> ObservedPolicy:
    spec = projected_spec(resource)
    place = resource.ref.place
    complete = verified_list(place, inventory, BINDING)
    relevant = []
    for binding in inventory.of_kind('admission', (BINDING,)):
        if binding.ref.place != place:
            continue
        candidate = binding.properties.get('spec', ABSENT)
        target = candidate.get('policyName', ABSENT) if isinstance(candidate, Mapping) else ABSENT
        if target == resource.ref.id:
            relevant.append(binding)
        if type(target) is not str or not target:
            complete = False
    return ObservedPolicy(resource, spec, tuple(relevant), complete)


def request_evidence(request: AdmissionRequest) -> dict:
    return {'namespace': request.namespace, 'apiGroup': request.group, 'apiVersion': request.version,
            'resource': request.resource, 'operation': request.operation}


def _actions(binding: Mapping) -> tuple[str, ...]:
    actions = names(binding, 'validationActions')
    if not actions or not set(actions) <= {'Deny', 'Warn', 'Audit'} or {'Deny', 'Warn'} <= set(actions):
        raise Unobserved('ValidationActionsUnavailable')
    return actions


def _binding(policy: Mapping, binding: Resource, request: AdmissionRequest, labels: LabelEvidence | None,
             kinds: tuple[ParameterKind, ...]) -> BindingObservation:
    evidence = {'binding': binding.ref.id, 'bindingUid': binding.properties.get('uid', ABSENT)}
    try:
        spec = projected_spec(binding)
        actions = _actions(spec)
        evidence.update(actions=actions, matchResources=spec.get('matchResources', ABSENT),
                        parameterReference=spec.get('paramRef', ABSENT))
        if 'Deny' not in actions:
            return BindingObservation('NonDeny', evidence)
        match = match_request(spec.get('matchResources', ABSENT), request, labels, binding=True)
        if match is False:
            return BindingObservation('OutsideScope', evidence)
        if match is None:
            raise Unobserved('BindingMatchUnresolved')
        evidence.update(parameter_handling(policy, spec, kinds, request.namespace))
        return BindingObservation('Deny', evidence)
    except UncoveredLabels as error:
        return BindingObservation('Unknown', {**evidence, 'reason': str(error), 'uncoveredLabelKeys': error.keys})
    except Unobserved as error:
        return BindingObservation('Unknown', {**evidence, 'reason': str(error)})


@dataclass(frozen=True, slots=True)
class ValidationScope:
    policy_matches: bool | None
    bindings_complete: bool
    bindings: tuple[BindingObservation, ...]
    namespace_labels: LabelEvidence | None

    def evidence(self) -> dict:
        return {'policyMatches': self.policy_matches, 'bindingListComplete': self.bindings_complete,
                'namespaceLabels': self.namespace_labels.values if self.namespace_labels is not None else ABSENT,
                'bindings': tuple({'scopeResult': record.status, **record.evidence} for record in self.bindings)}


def validation_scope(observed: ObservedPolicy, inventory: Inventory, request: AdmissionRequest,
                     kinds: tuple[ParameterKind, ...]) -> ValidationScope:
    labels = namespace_labels(observed.object.ref.place, inventory, request.namespace)
    scope = match_request(observed.spec.get('matchConstraints', ABSENT), request, labels)
    conditions = field(observed.spec, 'matchConditionsPresent', bool)
    if scope is True and conditions is True:
        scope = None  # The upstream projection proves presence only. Match expressions remain unobserved.
    bindings = () if scope is not True else tuple(
        _binding(observed.spec, binding, request, labels, kinds) for binding in observed.bindings
    )
    return ValidationScope(scope, observed.bindings_complete, bindings, labels)
