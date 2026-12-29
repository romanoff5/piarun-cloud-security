"""PCI-10A.10 cluster and admission rules for the offline assessment engine."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass

from piarun.model import CheckedItem, Evidence, Gap, GapStatus, Inventory, Level, Outcome, Place, Resource, RuleText
from piarun.rules import SERVICE
from piarun.rules.kubernetes import cluster_versions, namespace_policy, validating_admission
from piarun.rules.kubernetes.cluster_evidence import NAMESPACE, NODE, POLICY
from piarun.rules.kubernetes.cluster_profile import ClusterProfile
from piarun.rules.kubernetes.workload_evidence import ABSENT, Decision, Unobserved, unknown


_DOCS = 'https://v1-37.docs.kubernetes.io/'
_PSA = _DOCS + 'docs/concepts/security/pod-security-admission/'
_PSS = _DOCS + 'docs/concepts/security/pod-security-standards/'
_VAP = _DOCS + 'docs/reference/access-authn-authz/validating-admission-policy/'
_RELEASES = 'https://kubernetes.io/releases/'
_NODES = _DOCS + 'docs/concepts/architecture/nodes/'
_SKEW = _DOCS + 'releases/version-skew-policy/'


@dataclass(frozen=True, slots=True)
class _Control:
    id: str
    text: RuleText
    service: str
    kinds: tuple[str, ...]
    evaluate: Callable[[Resource | Place, Inventory, ClusterProfile], Decision | None]


@dataclass(frozen=True, slots=True)
class ClusterRule:
    control: _Control
    profile: ClusterProfile

    @property
    def id(self) -> str:
        return self.control.id

    @property
    def text(self) -> RuleText:
        return self.control.text

    @property
    def service(self) -> str:
        return self.control.service

    @property
    def kinds(self) -> tuple[str, ...]:
        return self.control.kinds

    @property
    def level(self) -> Level:
        return Level.WARNING

    def decide(self, subject: Resource | Place, inventory: Inventory) -> Iterator[CheckedItem | Gap]:
        try:
            outcome = self.control.evaluate(subject, inventory, self.profile)
        except Unobserved as error:
            outcome = unknown(str(error))
        if outcome is None:
            return
        values = {'profile': self.profile.revision, **outcome.values}
        if isinstance(subject, Resource):
            values.update(uid=subject.properties.get('uid', ABSENT), apiVersion=subject.properties.get('apiVersion', ABSENT))
            reference, place = subject.ref, subject.ref.place
        else:
            reference, place = subject, subject
        setting = 'serverVersion' if self.id == 'KSPM-CL-01' else ''
        yield CheckedItem(reference, outcome.outcome, Evidence(values, f'Kubernetes projection:{self.id}'), setting)
        if outcome.outcome is Outcome.INSECURE and outcome.values.get('unresolved'):
            yield Gap(place, GapStatus.PARTIAL, 'IncompleteAdmissionEvidence', self.id)


def _level(subject: Resource | Place, inventory: Inventory, p: ClusterProfile) -> Decision | None:
    return namespace_policy.enforcement_level(subject, p.namespaces) if isinstance(subject, Resource) else None


def _pin(subject: Resource | Place, inventory: Inventory, p: ClusterProfile) -> Decision | None:
    return namespace_policy.enforcement_pin(subject, p.namespaces) if isinstance(subject, Resource) else None


def _server(subject: Resource | Place, inventory: Inventory, p: ClusterProfile) -> Decision | None:
    return cluster_versions.control_plane(subject, inventory, p) if isinstance(subject, Place) else None


_CONTROLS = (
    _Control('KSPM-AD-01', RuleText('Namespace Pod Security enforcement level',
             'A permissive or missing enforce label leaves the required Namespace policy undeclared.',
             'Declare the required Pod Security Standards level on the Namespace enforce label.', (_PSA, _PSS)),
             'admission', (NAMESPACE,), _level),
    _Control('KSPM-AD-02', RuleText('Required validating admission deny binding',
             'A validation without a deny binding covering the intended requests may leave unsafe objects admissible.',
             'Declare a deny binding and match the required namespace, resources and operations.', (_VAP,)),
             'admission', (SERVICE, POLICY),
             lambda subject, inv, p: validating_admission.deny_scope(subject, inv, p.validating)),
    _Control('KSPM-AD-03', RuleText('Namespace Pod Security version pin',
             'An unpinned enforcement version lets upgrades change the declared Namespace policy.',
             'Set enforce-version to an approved supported Kubernetes minor.', (_PSA, _PSS)),
             'admission', (NAMESPACE,), _pin),
    _Control('KSPM-AD-04', RuleText('Validating admission failure handling',
             'Ignoring evaluation errors or permitting missing parameters can allow requests to avoid their validation.',
             'Use Fail for policy errors and Deny for missing parameters on required deny bindings.', (_VAP,)),
             'admission', (SERVICE, POLICY),
             lambda subject, inv, p: validating_admission.failure_handling(subject, inv, p.validating)),
    _Control('KSPM-CL-01', RuleText('Control-plane version policy',
             'A version outside the approved lifecycle or patch policy can miss security fixes.',
             'Upgrade to an approved patch on a supported platform release line.', (_RELEASES,)),
             'cluster', (SERVICE,), _server),
    _Control('KSPM-CL-02', RuleText('Kubelet version policy',
             'An outdated kubelet can miss node-side security fixes.',
             'Update the affected node pool to an approved kubelet patch on its supported release line.', (_NODES, _RELEASES)),
             'cluster', (SERVICE, NODE), cluster_versions.node_patch),
    _Control('KSPM-CL-03', RuleText('Kubelet/control-plane version skew',
             'Unsupported version skew can break interactions between kubelets and API servers.',
             'Align the kubelet version with the approved range across the control plane.', (_SKEW,)),
             'cluster', (SERVICE, NODE), lambda subject, inv, p: cluster_versions.node_skew(subject, inv, p.versions)),
)


def cluster_rules(profile: ClusterProfile) -> tuple[ClusterRule, ...]:
    """Return the seven approved cluster and admission controls."""
    return tuple(ClusterRule(control, profile) for control in _CONTROLS)
