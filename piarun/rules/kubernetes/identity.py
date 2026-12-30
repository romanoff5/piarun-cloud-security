"""PCI-10A.08 identity and access rules for the shared offline assessment engine."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass

from piarun.model import CheckedItem, Evidence, Gap, GapStatus, Inventory, Level, Outcome, Place, Resource, RuleText
from piarun.rules.kubernetes import identity_bindings, identity_tokens, rbac_permissions
from piarun.rules.kubernetes.identity_evidence import CLUSTER_BINDING, CLUSTER_ROLE, ROLE, ROLE_BINDING, namespace_of
from piarun.rules.kubernetes.identity_profile import IdentityProfile
from piarun.rules.kubernetes.workload_evidence import ABSENT, POD_FIELDS, Decision, Unobserved, inapplicable, unknown


_ROLES = (ROLE, CLUSTER_ROLE)
_BINDINGS = (ROLE_BINDING, CLUSTER_BINDING)
_WORKLOADS = tuple(POD_FIELDS)
_RBAC = 'https://v1-37.docs.kubernetes.io/docs/reference/access-authn-authz/rbac/'
_SA = 'https://v1-37.docs.kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/'
_AUTH = 'https://v1-37.docs.kubernetes.io/docs/reference/access-authn-authz/authentication/'
_POD = 'https://v1-37.docs.kubernetes.io/docs/reference/kubernetes-api/core/pod-v1/'


@dataclass(frozen=True, slots=True)
class _Control:
    id: str
    text: RuleText
    level: Level
    kinds: tuple[str, ...]
    evaluate: Callable[[Resource, Inventory, IdentityProfile], Decision]


@dataclass(frozen=True, slots=True)
class IdentityRule:
    control: _Control
    profile: IdentityProfile

    @property
    def id(self) -> str:
        return self.control.id

    @property
    def text(self) -> RuleText:
        return self.control.text

    @property
    def level(self) -> Level:
        return self.control.level

    @property
    def kinds(self) -> tuple[str, ...]:
        return self.control.kinds

    @property
    def service(self) -> str:
        return 'workloads' if self.kinds == _WORKLOADS else 'identity'

    def decide(self, subject: Resource | Place, inventory: Inventory) -> Iterator[CheckedItem | Gap]:
        if not isinstance(subject, Resource):
            return
        outcome = self._evaluate(subject, inventory)
        values = {'profile': self.profile.revision, 'uid': subject.properties.get('uid', ABSENT),
                  'apiVersion': subject.properties.get('apiVersion', ABSENT), **outcome.values}
        yield CheckedItem(subject.ref, outcome.outcome, Evidence(values, f'Kubernetes projection:{subject.ref.kind}'))
        if outcome.outcome is Outcome.INSECURE and outcome.values.get('unresolved'):
            yield Gap(subject.ref.place, GapStatus.PARTIAL, 'IncompleteIdentityEvidence', '.'.join(subject.ref.names))

    def _evaluate(self, resource: Resource, inventory: Inventory) -> Decision:
        try:
            namespace = namespace_of(resource)
            if namespace in self.profile.excluded_namespaces:
                return inapplicable('NamespaceOutsideIdentityPolicy', namespace=namespace)
            if resource.properties.get('projectionComplete', True) is not True:
                return unknown('IncompleteIdentityProjection')
            return self.control.evaluate(resource, inventory, self.profile)
        except Unobserved as error:
            return unknown(str(error))


_CONTROLS = (
    _Control('KSPM-ID-01', RuleText('Administrative RBAC binding',
             'An administrative role grants broad control to the bound subjects within the binding scope.',
             'Bind only approved subjects to an administrative role and limit the binding scope.', (_RBAC,)),
             Level.DANGER, _BINDINGS, lambda subject, inventory, p:
             identity_bindings.administrative_binding(subject, inventory, p.bindings)),
    _Control('KSPM-ID-02', RuleText('Wildcard RBAC declaration',
             'Wildcard permissions can cover additional operations as APIs and resources change.',
             'List the required verbs, resources and API groups explicitly.', (_RBAC,)),
             Level.WARNING, _ROLES, lambda subject, _, p:
             rbac_permissions.check_role(subject, p.roles.wildcard, rbac_permissions.wildcard)),
    _Control('KSPM-ID-03', RuleText('Automatic ServiceAccount token mount',
             'An unnecessary API token exposes the ServiceAccount identity to the workload.',
             'Disable automount on the workload or ServiceAccount where the workload needs no API token.', (_SA,)),
             Level.WARNING, _WORKLOADS, lambda subject, inventory, p:
             identity_tokens.automatic_mount(subject, inventory, p.tokens)),
    _Control('KSPM-ID-04', RuleText('Credential-bearing resource permissions',
             'Roles can declare access to Secret resources or permission to issue ServiceAccount tokens.',
             'Remove unnecessary permissions and restrict approved access to the required scope.', (_RBAC,)),
             Level.DANGER, _ROLES, lambda subject, _, p:
             rbac_permissions.check_role(subject, p.roles.credentials, rbac_permissions.credentials)),
    _Control('KSPM-ID-05', RuleText('Delegated authorization powers',
             'Binding, escalation and impersonation permissions delegate authorization powers.',
             'Remove unneeded delegated permissions and bound each approved rule to the intended resources.', (_RBAC, _AUTH)),
             Level.DANGER, _ROLES, lambda subject, _, p:
             rbac_permissions.check_role(subject, p.roles.delegation, rbac_permissions.delegated)),
    _Control('KSPM-ID-06', RuleText('Explicit ServiceAccount token projection',
             'A projected API token is available to workloads with access to the projected volume.',
             'Remove unnecessary projections or constrain the audience and requested duration.', (_SA, _POD)),
             Level.WARNING, _WORKLOADS, lambda subject, inventory, p:
             identity_tokens.explicit_projections(subject, inventory, p.tokens)),
    _Control('KSPM-ID-07', RuleText('Broad identity RBAC binding',
             'A broad Kubernetes identity can give the same permissions to unintended subjects.',
             'Use a narrower subject or explicitly approve a necessary discovery grant.', (_RBAC, _AUTH)),
             Level.WARNING, _BINDINGS, lambda subject, _, p: identity_bindings.broad_identity_binding(subject, p.bindings)),
)


def identity_rules(profile: IdentityProfile) -> tuple[IdentityRule, ...]:
    """Return the seven approved controls. Submit their input through the existing assessment engine."""
    return tuple(IdentityRule(control, profile) for control in _CONTROLS)
