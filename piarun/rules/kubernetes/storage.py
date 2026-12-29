"""PCI-10A.11 sensitive configuration and storage rules for the offline assessment engine."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass

from piarun.model import CheckedItem, Evidence, Gap, GapStatus, Inventory, Level, Outcome, Place, Resource, RuleText
from piarun.rules.kubernetes import claim_controls, workload_secrets, workload_volumes
from piarun.rules.kubernetes.storage_evidence import CLAIM
from piarun.rules.kubernetes.storage_profile import StorageProfile
from piarun.rules.kubernetes.workload_evidence import ABSENT, POD_FIELDS, Decision, Unobserved, unknown


_WORKLOADS = tuple(POD_FIELDS)
_CLAIMS = (CLAIM,)
_DOCS = 'https://v1-37.docs.kubernetes.io/docs/concepts/'
_SECRETS = _DOCS + 'security/secrets-good-practices/'
_PROJECTED = _DOCS + 'storage/projected-volumes/'
_PV = _DOCS + 'storage/persistent-volumes/'
_SC = _DOCS + 'storage/storage-classes/'
_VOLUMES = _DOCS + 'storage/volumes/'


@dataclass(frozen=True, slots=True)
class _Control:
    id: str
    text: RuleText
    kinds: tuple[str, ...]
    evaluate: Callable[[Resource, Inventory, StorageProfile], Decision]


@dataclass(frozen=True, slots=True)
class StorageRule:
    control: _Control
    profile: StorageProfile

    @property
    def id(self) -> str:
        return self.control.id

    @property
    def text(self) -> RuleText:
        return self.control.text

    @property
    def kinds(self) -> tuple[str, ...]:
        return self.control.kinds

    @property
    def service(self) -> str:
        return 'storage' if self.kinds == _CLAIMS else 'workloads'

    @property
    def level(self) -> Level:
        return Level.WARNING

    def decide(self, subject: Resource | Place, inventory: Inventory) -> Iterator[CheckedItem | Gap]:
        if not isinstance(subject, Resource):
            return
        try:
            result = self.control.evaluate(subject, inventory, self.profile)
        except Unobserved as error:
            result = unknown(str(error))
        values = {'profile': self.profile.revision, 'uid': subject.properties.get('uid', ABSENT),
                  'apiVersion': subject.properties.get('apiVersion', ABSENT), **result.values}
        yield CheckedItem(subject.ref, result.outcome, Evidence(values, f'Kubernetes projection:{subject.ref.kind}'))
        if result.outcome is Outcome.INSECURE and result.values.get('unresolved'):
            yield Gap(subject.ref.place, GapStatus.PARTIAL, 'IncompleteStorageEvidence', '.'.join(subject.ref.names))


_CONTROLS = (
    _Control('KSPM-SC-01', RuleText('All-key Secret environment injection',
             'Injecting every key can expose credentials that the container does not require.',
             'Use narrowly scoped secretKeyRef declarations or approve the necessary all-key reference.', (_SECRETS,)),
             _WORKLOADS, lambda subject, _, p: workload_secrets.environment_references(subject, p.environment)),
    _Control('KSPM-SC-02', RuleText('Claim volume retention declaration',
             'An unsuitable reclaim policy can discard data when a classified claim is released.',
             'Use Retain on the bound volume or select an appropriate class before provisioning.', (_PV, _SC)),
             _CLAIMS, lambda subject, inv, p: claim_controls.retention(subject, inv, p.claims)),
    _Control('KSPM-SC-03', RuleText('All-key Secret volume projection',
             'An unrestricted volume projection makes unnecessary Secret keys available as files.',
             'Select only required keys for direct and projected Secret volumes.', (_SECRETS, _PROJECTED)),
             _WORKLOADS, lambda subject, inv, p: workload_secrets.volume_references(subject, inv, p.secret_volumes)),
    _Control('KSPM-SC-04', RuleText('Workload volume source declaration',
             'An unapproved volume source can expose data outside the workload storage policy.',
             'Replace the declaration with an approved source type.', (_VOLUMES,)),
             _WORKLOADS, lambda subject, _, p: workload_volumes.source_types(subject, p.volume_sources)),
    _Control('KSPM-SC-05', RuleText('Node-local or host-backed claim volume',
             'A local or host-backed PersistentVolume can expose classified data through the node.',
             'Provision a compliant backing volume and move the classified claim under the storage policy.', (_PV,)),
             _CLAIMS, lambda subject, inv, p: claim_controls.backing_type(subject, inv, p.claims)),
    _Control('KSPM-SC-06', RuleText('Claim single-Pod access declaration',
             'Node-scoped or shared access can allow other Pods to mount classified data.',
             'Use ReadWriteOncePod on the claim and bound volume with verified CSI support.', (_PV,)),
             _CLAIMS, lambda subject, inv, p: claim_controls.single_pod_access(subject, inv, p.claims)),
)


def storage_rules(profile: StorageProfile) -> tuple[StorageRule, ...]:
    """Return the six approved storage and sensitive configuration controls."""
    return tuple(StorageRule(control, profile) for control in _CONTROLS)
