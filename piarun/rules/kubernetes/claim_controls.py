"""Evaluate reclaim, backing-type and access-mode declarations for classified claims."""

from __future__ import annotations

from collections.abc import Mapping

from piarun.model import Inventory, Resource
from piarun.rules.kubernetes.network_profile import NamespacedName
from piarun.rules.kubernetes.storage_evidence import observations, observed_name
from piarun.rules.kubernetes.storage_profile import ClaimPolicy, SinglePodCapability
from piarun.rules.kubernetes.volume_claims import Claim, claim_name, intended_class, read_binding, read_claim
from piarun.rules.kubernetes.workload_evidence import (
    ABSENT, Decision, Unobserved, decision, field, inapplicable, names, unknown,
)
from piarun.rules.kubernetes.workload_volumes import volume_source


_LOCAL = frozenset({'local', 'hostPath'})
_PV_TYPES = _LOCAL | frozenset({
    'awsElasticBlockStore', 'azureDisk', 'azureFile', 'cephfs', 'cinder', 'csi', 'fc', 'flexVolume', 'flocker',
    'gcePersistentDisk', 'glusterfs', 'iscsi', 'nfs', 'photonPersistentDisk', 'portworxVolume', 'quobyte', 'rbd',
    'scaleIO', 'storageos', 'vsphereVolume',
})
_ACCESS_MODES = frozenset({'ReadWriteOncePod', 'ReadWriteOnce', 'ReadOnlyMany', 'ReadWriteMany'})


def _outside_claim_scope(resource: Resource, selected: frozenset[NamespacedName] | None) -> Decision | None:
    name = claim_name(resource)
    if selected is None:
        return unknown('ClaimClassificationUnavailable', claimNamespace=name.namespace)
    if name not in selected:
        return inapplicable('ClaimOutsideStoragePolicy', claimNamespace=name.namespace)
    return None


def _reclaim(claim: Claim, inventory: Inventory) -> tuple[str, dict]:
    if claim.phase == 'Bound':
        binding = read_binding(claim, inventory)
        policy = field(binding.spec, 'persistentVolumeReclaimPolicy', str)
        if policy not in ('Retain', 'Delete', 'Recycle'):
            raise Unobserved('BoundReclaimPolicyUnavailable')
        return policy, {**binding.evidence(), 'policySource': 'boundVolume'}
    selected = intended_class(claim, inventory)
    policy = field(selected.properties, 'reclaimPolicy', str)
    if policy is ABSENT and selected.properties.get('apiVersion') == 'storage.k8s.io/v1':
        policy = 'Delete'
    if policy not in ('Retain', 'Delete'):
        raise Unobserved('IntendedReclaimPolicyUnavailable')
    return policy, {'storageClass': selected.ref.id, 'classUid': selected.properties.get('uid', ABSENT),
                    'policySource': 'intendedStorageClass'}


def retention(resource: Resource, inventory: Inventory, policy: ClaimPolicy) -> Decision:
    skip = _outside_claim_scope(resource, policy.retention)
    if skip is not None:
        return skip
    claim = read_claim(resource)
    try:
        reclaim, evidence = _reclaim(claim, inventory)
    except Unobserved as error:
        return unknown(str(error), **claim.evidence())
    return decision(reclaim == 'Retain', reclaimPolicy=reclaim, **evidence, **claim.evidence())


def backing_type(resource: Resource, inventory: Inventory, policy: ClaimPolicy) -> Decision:
    skip = _outside_claim_scope(resource, policy.trusted_backing)
    if skip is not None:
        return skip
    claim = read_claim(resource)
    if claim.phase == 'Pending':
        return inapplicable('ClaimNotBound', **claim.evidence())
    try:
        binding = read_binding(claim, inventory)
        backing = volume_source(binding.spec)
    except Unobserved as error:
        return unknown(str(error), **claim.evidence())
    if backing not in _PV_TYPES:
        return unknown('BackingTypeUnclassified', sourceType=backing, **binding.evidence(), **claim.evidence())
    return decision(backing not in _LOCAL, sourceType=backing, **binding.evidence(), **claim.evidence())


def _access_modes(claim: Mapping, volume: Mapping, **evidence) -> Decision:
    covered, violations, unresolved = [], [], []
    for location, source in (('claim', claim), ('volume', volume)):
        try:
            modes = names(source, 'accessModes')
            if not modes or not set(modes) <= _ACCESS_MODES:
                raise Unobserved('StorageAccessModesUnavailable')
        except Unobserved as error:
            unresolved.append({'location': location, 'reason': str(error)})
            continue
        row = {'location': location, 'accessModes': modes}
        covered.append(row)
        if set(modes) != {'ReadWriteOncePod'}:
            violations.append(row)
    return observations(tuple(covered), tuple(violations), tuple(unresolved), **evidence)


def single_pod_access(resource: Resource, inventory: Inventory, policy: ClaimPolicy) -> Decision:
    skip = _outside_claim_scope(resource, policy.single_pod)
    if skip is not None:
        return skip
    claim = read_claim(resource)
    if claim.phase == 'Pending':
        return inapplicable('ClaimNotBound', **claim.evidence())
    try:
        binding = read_binding(claim, inventory)
        backing = volume_source(binding.spec)
        identity = SinglePodCapability(binding.volume.ref.id, observed_name(binding.volume.properties, 'uid'))
    except Unobserved as error:
        return unknown(str(error), **claim.evidence())
    evidence = {**claim.evidence(), **binding.evidence(), 'sourceType': backing}
    if backing != 'csi' or identity not in policy.single_pod_csi:
        return unknown('SinglePodCSICapabilityUnverified', **evidence)
    return _access_modes(claim.spec, binding.spec, **evidence)
