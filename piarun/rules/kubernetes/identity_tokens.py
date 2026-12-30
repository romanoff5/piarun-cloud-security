"""Evaluate token delivery declarations without observing credentials or token claims."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace

from piarun.model import Inventory, Outcome, Resource
from piarun.rules.kubernetes.identity_evidence import SERVICE_ACCOUNT, identity_resource, namespace_of, summarize, text_field
from piarun.rules.kubernetes.identity_profile import MountApproval, ProjectionApproval, TokenPolicy, WorkloadIdentity
from piarun.rules.kubernetes.workload_evidence import (
    ABSENT, Decision, Unobserved, decision, document, entries, field, inapplicable, minor_version, pod_spec, unknown,
)
from piarun.rules.kubernetes.workload_profile import SUPPORTED_MINORS


_AUTOMOUNT = 'automountServiceAccountToken'
_AUTOMOUNT_DEFAULT_MINORS = frozenset({35, 36, 37, 38})
_REQUEST_DEFAULT_SECONDS = 3600
_REQUEST_MIN_SECONDS = 600


def _workload(resource: Resource) -> WorkloadIdentity:
    namespace = namespace_of(resource)
    if namespace is None:
        raise Unobserved('InvalidNamespaceScope')
    return WorkloadIdentity(resource.ref.kind, namespace, resource.ref.id)


def _server_minor(resource: Resource, inventory: Inventory) -> int | None:
    cluster = replace(resource.ref.place, service='cluster')
    return minor_version(inventory.look_up(cluster, 'serverVersion').value)


def _account_automount(setting: object, known_defaults: bool) -> tuple[bool, str]:
    if setting is not ABSENT:
        return setting, 'serviceAccount'
    if known_defaults:
        return True, 'kubernetesDefault'
    raise Unobserved('AutomountDefaultUnavailable')


def automatic_mount(resource: Resource, inventory: Inventory, policy: TokenPolicy) -> Decision:
    if policy.automatic is None:
        return unknown('AutomaticMountPolicyUnavailable')
    spec, workload = pod_spec(resource), _workload(resource)
    configured = field(spec, _AUTOMOUNT, bool)
    account_name = field(spec, 'serviceAccountName', str)
    if configured is False:
        return decision(True, effectiveAutomount=False, settingSource='podSpec', serviceAccount=account_name)
    known_defaults = _server_minor(resource, inventory) in _AUTOMOUNT_DEFAULT_MINORS
    if account_name in (ABSENT, ''):
        if not known_defaults:
            return _missing_account(workload, configured, policy.automatic)
        account_name = 'default'
    if not account_name.isprintable() or not account_name.strip():
        return unknown('InvalidServiceAccountReference')
    grant = MountApproval(workload, account_name)
    if configured is True:
        return decision(grant in policy.automatic, effectiveAutomount=True, settingSource='podSpec',
                        serviceAccount=account_name, serviceAccountNamespace=workload.namespace, podAutomount=True)
    return _inherited_mount(resource, inventory, grant, policy.automatic, known_defaults)


def _missing_account(workload: WorkloadIdentity, configured: object, approvals: frozenset[MountApproval]) -> Decision:
    reason = 'DefaultServiceAccountUnavailable'
    if configured is True and not any(grant.workload == workload for grant in approvals):
        return decision(False, effectiveAutomount=True, settingSource='podSpec', serviceAccount=ABSENT, reason=reason)
    return unknown(reason, podAutomount=configured)


def _inherited_mount(resource: Resource, inventory: Inventory, grant: MountApproval,
                     approvals: frozenset[MountApproval], known_defaults: bool) -> Decision:
    evidence = {'serviceAccount': grant.service_account, 'serviceAccountNamespace': grant.workload.namespace}
    account = identity_resource(
        inventory, resource.ref.place, SERVICE_ACCOUNT, grant.service_account, grant.workload.namespace,
    )
    if account is None:
        return unknown('ServiceAccountUnavailable', **evidence)
    evidence['serviceAccountUid'] = account.properties.get('uid', ABSENT)
    try:
        if account.properties.get('projectionComplete', True) is not True:
            raise Unobserved('IncompleteServiceAccountProjection')
        setting = field(account.properties, _AUTOMOUNT, bool)
        evidence['serviceAccountAutomount'] = setting
        enabled, source = _account_automount(setting, known_defaults)
    except Unobserved as error:
        return unknown(str(error), **evidence)
    return decision(not enabled or grant in approvals, effectiveAutomount=enabled, settingSource=source, **evidence)


def _projected_tokens(volume: Mapping) -> tuple:
    tokens = entries(volume, 'serviceAccountTokens')
    source = text_field(volume, 'sourceType')
    if tokens and source != 'projected':
        raise Unobserved('InvalidTokenProjectionSource')
    return tokens


def _token_result(value: object, volume: str, approvals: tuple[ProjectionApproval, ...],
                  known_defaults: bool, live_pod: bool) -> Decision:
    try:
        token = document(value, optional=False)
        origin = field(token, 'origin', str)
        if origin == 'automatic' and live_pod:
            return inapplicable('AutomaticProjection', volume=volume, origin='automatic')
        if origin != 'explicit' and (live_pod or origin is not ABSENT):
            return unknown('ProjectionOriginUnverified', volume=volume)
        audience = field(token, 'audienceClass', str)
        requested = field(token, 'expirationSeconds', int)
    except Unobserved as error:
        return unknown(str(error), volume=volume)
    evidence = {'volume': volume, 'origin': 'explicit', 'originSource': 'projection' if live_pod else 'controllerTemplate',
                'audienceClass': audience, 'requestedSeconds': requested}
    if not approvals:
        return decision(False, **evidence)
    seconds = _REQUEST_DEFAULT_SECONDS if requested is ABSENT and known_defaults else requested
    if audience in (ABSENT, '') or seconds is ABSENT or seconds < _REQUEST_MIN_SECONDS:
        return unknown('ProjectionParametersUnavailable', **evidence)
    matches = any(approval.audience_class == audience and seconds <= approval.max_seconds for approval in approvals)
    return decision(matches, effectiveRequestedSeconds=seconds, **evidence)


def _volume_decisions(volume: Mapping, approvals: tuple[ProjectionApproval, ...],
                      known_defaults: bool, live_pod: bool) -> tuple[Decision, ...]:
    tokens = _projected_tokens(volume)
    if not tokens:
        return ()
    name = text_field(volume, 'name')
    allowed = tuple(approval for approval in approvals if approval.volume == name)
    return tuple(_token_result(token, name, allowed, known_defaults, live_pod) for token in tokens)


def explicit_projections(resource: Resource, inventory: Inventory, policy: TokenPolicy) -> Decision:
    if policy.projections is None:
        return unknown('ProjectionPolicyUnavailable')
    spec, workload = pod_spec(resource), _workload(resource)
    approvals = tuple(approval for approval in policy.projections if approval.workload == workload)
    known_defaults = _server_minor(resource, inventory) in SUPPORTED_MINORS
    live_pod = workload.kind == 'core/pods'
    observed, unresolved = [], []
    for data in entries(spec, 'volumes'):
        try:
            observed.extend(_volume_decisions(document(data, optional=False), approvals, known_defaults, live_pod))
        except Unobserved as error:
            unresolved.append(str(error))
    violations = tuple(item.values for item in observed if item.outcome is Outcome.INSECURE)
    unresolved.extend(str(item.values['reason']) for item in observed if item.outcome is Outcome.UNKNOWN)
    return summarize(violations, tuple(sorted(set(unresolved))), projections=tuple(item.values for item in observed))
