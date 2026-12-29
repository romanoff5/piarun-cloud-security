"""Evaluate Secret reference declarations without reading Secret objects or values."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from functools import partial
import re

from piarun.model import Inventory, Resource
from piarun.rules.kubernetes.cluster_evidence import server_version
from piarun.rules.kubernetes.identity_profile import WorkloadIdentity
from piarun.rules.kubernetes.storage_evidence import observations, observed_name
from piarun.rules.kubernetes.storage_profile import AllKeysApproval, KeySelectionPolicy
from piarun.rules.kubernetes.workload_evidence import (
    ABSENT, CONTAINER_FIELDS, Decision, Unobserved, document, entries, field, inapplicable, minor_version, pod_spec, unknown,
    workload_namespace,
)
from piarun.rules.kubernetes.workload_profile import SUPPORTED_MINORS


_DNS_LABEL = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?')
_KEY = re.compile(r'[A-Za-z0-9_.-]{1,253}')


@dataclass(frozen=True, slots=True)
class ReferenceSite:
    location: str
    name: str
    references: tuple
    source: str | None = None


def _secret_name(value: Mapping) -> str:
    name = observed_name(value, 'name')
    if len(name) > 253 or not all(_DNS_LABEL.fullmatch(label) for label in name.split('.')):
        raise Unobserved('InvalidSecretReferenceName')
    return name


def _key(value: object) -> str:
    if type(value) is not str or _KEY.fullmatch(value) is None:
        raise Unobserved('SecretKeySelectionUnavailable')
    return value


def _environment_selection(value: Mapping) -> tuple[str, tuple[str, ...]]:
    source, key = field(value, 'source', str), field(value, 'key', str)
    if source == 'envFrom' and key in (ABSENT, ''):
        return 'all', ()
    if source in (ABSENT, 'secretKeyRef') and key is not ABSENT:
        return 'explicit', (_key(key),)
    raise Unobserved('EnvironmentReferenceSourceUnavailable')


def _volume_selection(value: Mapping, *, defaults_known: bool) -> tuple[str, tuple[str, ...]]:
    raw_keys = field(value, 'keys', tuple)
    if raw_keys is ABSENT:
        raise Unobserved('VolumeKeySelectionUnavailable')
    keys = tuple(_key(key) for key in raw_keys)
    legacy_key = field(value, 'key', str)
    if legacy_key not in (ABSENT, '') and keys != (legacy_key,):
        raise Unobserved('ConflictingVolumeKeySelection')
    if keys:
        return 'explicit', keys
    if defaults_known:
        return 'all', ()
    raise Unobserved('EmptyVolumeSelectorSemanticsUnavailable')


def _containers(spec: Mapping) -> Iterator[ReferenceSite | dict]:
    if 'containers' not in spec:
        yield {'location': 'containers', 'reason': 'ApplicationContainersUnavailable'}
    for location in CONTAINER_FIELDS:
        for data in entries(spec, location):
            try:
                container = document(data, optional=False)
                yield ReferenceSite(location, observed_name(container, 'name'), entries(container, 'secretReferences'))
            except Unobserved as error:
                yield {'location': location, 'reason': str(error)}


def _volumes(spec: Mapping) -> Iterator[ReferenceSite | dict]:
    for data in entries(spec, 'volumes'):
        try:
            volume = document(data, optional=False)
            name, source = observed_name(volume, 'name'), observed_name(volume, 'sourceType')
            references = entries(volume, 'secretReferences')
            if source == 'secret' and len(references) != 1 or references and source not in ('secret', 'projected'):
                raise Unobserved('VolumeSecretReferenceShapeUnavailable')
            if source in ('secret', 'projected'):
                yield ReferenceSite('volumes', name, references, source)
        except Unobserved as error:
            yield {'location': 'volumes', 'reason': str(error)}


def _reference_row(value: object, read_selection) -> dict:
    record = document(value, optional=False)
    name = _secret_name(record)
    selection, keys = read_selection(record)
    return {'secretName': name, 'selection': selection, 'keys': keys, 'optional': field(record, 'optional', bool)}


def _references(subject: Resource, policy: KeySelectionPolicy, sites: Callable[[Mapping], Iterator[ReferenceSite | dict]],
                 selection: Callable[[Mapping], tuple[str, tuple[str, ...]]]) -> Decision:
    namespace = workload_namespace(subject)
    if policy.namespaces is None:
        return unknown('KeySelectionPolicyUnavailable')
    if namespace not in policy.namespaces:
        return inapplicable('NamespaceOutsideKeySelectionPolicy', namespace=namespace)
    workload = WorkloadIdentity(subject.ref.kind, namespace, subject.ref.id)
    covered, violations, unresolved = [], [], []
    for site in sites(pod_spec(subject)):
        if isinstance(site, dict):
            unresolved.append(site)
            continue
        evidence = {'location': site.location, 'owner': site.name, 'volumeSource': site.source}
        for reference in site.references:
            try:
                row = {**evidence, **_reference_row(reference, selection)}
            except Unobserved as error:
                unresolved.append({**evidence, 'reason': str(error)})
                continue
            covered.append(row)
            approval = AllKeysApproval(workload, site.location, site.name, row['secretName'])
            if row['selection'] == 'all' and approval not in policy.approvals:
                violations.append(row)
    return observations(tuple(covered), tuple(violations), tuple(unresolved), secretNamespace=namespace)


def environment_references(subject: Resource, policy: KeySelectionPolicy) -> Decision:
    return _references(subject, policy, _containers, _environment_selection)


def volume_references(subject: Resource, inventory: Inventory, policy: KeySelectionPolicy) -> Decision:
    observed = server_version(subject.ref.place, inventory)
    known = minor_version(observed) in SUPPORTED_MINORS
    result = _references(subject, policy, _volumes, partial(_volume_selection, defaults_known=known))
    return Decision(result.outcome, {**result.values, 'serverVersion': observed})
