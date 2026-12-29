"""Resolve projected PVC, PV and StorageClass relationships by scoped identity."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from piarun.model import Inventory, Resource
from piarun.rules.kubernetes.cluster_evidence import verified_list
from piarun.rules.kubernetes.network_profile import NamespacedName
from piarun.rules.kubernetes.storage_evidence import STORAGE_CLASS, VOLUME, cluster_resource, observed_name, require_complete
from piarun.rules.kubernetes.workload_evidence import ABSENT, Unobserved, document, field, workload_namespace


def claim_name(resource: Resource) -> NamespacedName:
    return NamespacedName(workload_namespace(resource), resource.ref.id)


@dataclass(frozen=True, slots=True)
class Claim:
    resource: Resource
    name: NamespacedName
    phase: str
    spec: Mapping

    @property
    def volume_name(self):
        return field(self.spec, 'volumeName', str)

    @property
    def class_name(self):
        return field(self.spec, 'storageClassName', str)

    def evidence(self) -> dict:
        return {'claimNamespace': self.name.namespace, 'claimName': self.name.name, 'claimPhase': self.phase,
                'requestedVolume': self.volume_name, 'requestedClass': self.class_name}


def read_claim(resource: Resource) -> Claim:
    require_complete(resource)
    status = document(resource.properties.get('status', ABSENT), optional=False)
    phase = field(status, 'phase', str)
    if phase not in ('Bound', 'Pending'):
        raise Unobserved('ClaimBindingPhaseUnavailable')
    return Claim(resource, claim_name(resource), phase, document(resource.properties.get('spec', ABSENT), optional=False))


@dataclass(frozen=True, slots=True)
class ClaimBinding:
    volume: Resource
    spec: Mapping

    def evidence(self) -> dict:
        reference = {name: self.spec['claimRef'][name] for name in ('namespace', 'name', 'uid')}
        return {'volumeName': self.volume.ref.id, 'volumeUid': self.volume.properties.get('uid', ABSENT),
                'volumeClass': self.spec.get('storageClassName', ABSENT), 'claimRef': reference}


def _assert_class_agreement(claim: Claim, spec: Mapping) -> None:
    volume_class = field(spec, 'storageClassName', str)
    if claim.class_name is not ABSENT and volume_class is not ABSENT and claim.class_name != volume_class:
        raise Unobserved('ConflictingStorageClasses')


def read_binding(claim: Claim, inventory: Inventory) -> ClaimBinding:
    if claim.phase != 'Bound' or claim.volume_name in (ABSENT, ''):
        raise Unobserved('BoundVolumeReferenceUnavailable')
    volume = cluster_resource(inventory, claim.resource.ref.place, VOLUME, claim.volume_name)
    if volume is None:
        raise Unobserved('BoundVolumeUnavailable')
    require_complete(volume)
    spec = document(volume.properties.get('spec', ABSENT), optional=False)
    reference = document(spec.get('claimRef', ABSENT), optional=False)
    expected = claim.name.namespace, claim.name.name, observed_name(claim.resource.properties, 'uid')
    observed = tuple(observed_name(reference, name) for name in ('namespace', 'name', 'uid'))
    if observed != expected:
        raise Unobserved('VolumeClaimIdentityMismatch')
    _assert_class_agreement(claim, spec)
    return ClaimBinding(volume, spec)


def intended_class(claim: Claim, inventory: Inventory) -> Resource:
    if claim.volume_name not in (ABSENT, ''):
        raise Unobserved('PendingPreboundVolumeUnresolved')
    place, name = claim.resource.ref.place, claim.class_name
    if name == '':
        raise Unobserved('ClaimExplicitlyHasNoStorageClass')
    if name is not ABSENT:
        resource = cluster_resource(inventory, place, STORAGE_CLASS, name)
        if resource is None:
            raise Unobserved('IntendedStorageClassUnavailable')
        require_complete(resource)
        return resource
    if not verified_list(place, inventory, STORAGE_CLASS):
        raise Unobserved('StorageClassListIncomplete')
    defaults = [resource for resource in inventory.of_kind('storage', (STORAGE_CLASS,))
                if resource.ref.place == place and field(resource.properties, 'defaultClass', bool) is True]
    if len(defaults) != 1:
        raise Unobserved('DefaultStorageClassAmbiguous' if defaults else 'DefaultStorageClassUnavailable')
    require_complete(defaults[0])
    return defaults[0]
