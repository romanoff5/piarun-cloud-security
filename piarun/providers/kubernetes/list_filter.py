"""Turn a raw list of the Kubernetes API into the approved evidence. This is the only place that sees raw objects."""

from __future__ import annotations

from collections.abc import Callable, Mapping

from piarun.providers.kubernetes.auth import SessionError
from piarun.providers.kubernetes.capabilities import ApiResource
from piarun.providers.kubernetes.discovery_formats import group_version
from piarun.providers.kubernetes.projection import ListRequest, ProjectedPage
from piarun.providers.kubernetes.raw_objects import InvalidObject, listed, only_source, part, select
from piarun.providers.kubernetes.resource_fields import LABELED, item_fields
from piarun.providers.kubernetes.workload_filter import pod_evidence


_CLASS_ANNOTATION = 'volume.beta.kubernetes.io/storage-class'
_DEFAULT_ANNOTATIONS = ('storageclass.kubernetes.io/is-default-class', 'storageclass.beta.kubernetes.io/is-default-class')
_VOLUME_FIELDS = frozenset({
    'accessModes', 'capacity', 'claimRef', 'mountOptions', 'nodeAffinity', 'persistentVolumeReclaimPolicy', 'storageClassName',
    'volumeAttributesClassName', 'volumeMode',
})


def filtered_page(request: ListRequest, document: Mapping) -> ProjectedPage:
    """Check the list and keep the approved fields of its objects. An invalid object becomes an empty one, which is a gap."""
    try:
        return _page(request, document)
    except InvalidObject:
        pass
    raise SessionError('invalid_response')


def _page(request: ListRequest, document: Mapping) -> ProjectedPage:
    kind, metadata = document.get('kind'), part(document, 'metadata')
    version, token = metadata.get('resourceVersion'), metadata.get('continue')
    if (document.get('apiVersion') != group_version(request.resource.group) or type(kind) is not str
            or not kind.endswith('List') or type(version) is not str or type(token) not in (str, type(None))):
        raise InvalidObject
    items = document.get('items')
    if items is not None and not isinstance(items, list):
        raise InvalidObject
    return ProjectedPage(tuple(_item(request.resource, entry) for entry in items or ()), version, token or None,
                         label_coverage='all' if request.resource in LABELED else None)


def _item(resource: ApiResource, entry: object) -> Mapping:
    try:
        raw = part({'object': entry}, 'object')
        derive = _DERIVED.get(resource)
        return select(derive(raw) if derive else raw, item_fields(resource))
    except InvalidObject:
        return {}


def _pod(raw: Mapping) -> dict:
    owners = [owner for owner in listed(part(raw, 'metadata'), 'ownerReferences') if owner.get('controller') is True]
    metadata = {**part(raw, 'metadata'), 'ownerReference': owners[0] if len(owners) == 1 else None}
    return {**raw, 'metadata': metadata, 'spec': _specification(raw)}


def _specification(owner: Mapping) -> dict | None:
    return None if owner.get('spec') is None else pod_evidence(part(owner, 'spec'))


def _controller(raw: Mapping) -> dict:
    spec = part(raw, 'spec')
    return {**raw, 'spec': {**spec, 'template': {'spec': _specification(part(spec, 'template'))}}}


def _cron_job(raw: Mapping) -> dict:
    return {**raw, 'spec': {'jobTemplate': _controller(part(raw, 'spec', 'jobTemplate'))}}


def _volume(raw: Mapping) -> dict:
    spec = part(raw, 'spec')
    return _with_class({**raw, 'spec': {**spec, 'sourceType': only_source(spec, _VOLUME_FIELDS)}})


def _with_class(raw: Mapping) -> dict:
    """The annotation is older than the field, and Kubernetes still prefers it."""
    spec = part(raw, 'spec')
    name = part(raw, 'metadata', 'annotations').get(_CLASS_ANNOTATION)
    return {**raw, 'spec': spec if name is None else {**spec, 'storageClassName': name}}


def _storage_class(raw: Mapping) -> dict:
    annotations = part(raw, 'metadata', 'annotations')
    return {**raw, 'defaultClass': any(annotations.get(name) == 'true' for name in _DEFAULT_ANNOTATIONS)}


def _admission_policy(raw: Mapping) -> dict:
    spec = part(raw, 'spec')
    return {**raw, 'spec': {**spec, 'matchConditionsPresent': any(True for _ in listed(spec, 'matchConditions'))}}


_DERIVED: dict[ApiResource, Callable[[Mapping], dict]] = {
    ApiResource('', 'pods'): _pod,
    ApiResource('', 'persistentvolumes'): _volume,
    ApiResource('', 'persistentvolumeclaims'): _with_class,
    ApiResource('admissionregistration.k8s.io', 'validatingadmissionpolicies'): _admission_policy,
    ApiResource('apps', 'daemonsets'): _controller,
    ApiResource('apps', 'deployments'): _controller,
    ApiResource('apps', 'statefulsets'): _controller,
    ApiResource('batch', 'cronjobs'): _cron_job,
    ApiResource('batch', 'jobs'): _controller,
    ApiResource('storage.k8s.io', 'storageclasses'): _storage_class,
}
