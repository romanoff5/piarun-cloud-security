"""Validate already-projected Kubernetes evidence and normalize it into the shared model."""

from __future__ import annotations

from collections.abc import Mapping

from piarun.model import Place, Resource, ResourceRef
from piarun.providers.kubernetes.auth import SessionError
from piarun.providers.kubernetes.capabilities import ApiResource
from piarun.providers.kubernetes.discovery_formats import group_version
from piarun.providers.kubernetes.projection import LabelCoverage, ListRequest, valid_label_coverage
from piarun.providers.kubernetes.rbac import collection_path
from piarun.providers.kubernetes.resource_fields import LABELED, LABELS, RESOURCE_FIELDS


_NAMESPACES = ApiResource('', 'namespaces')
_PODS = ApiResource('', 'pods')
_OWNER_REFERENCE = {'apiVersion': str, 'kind': str, 'name': str, 'uid': str, 'controller': bool}


class InvalidProjection(ValueError):
    """The reader returned evidence outside its declared shape or scope."""


def normalize(place: Place, request: ListRequest, item: Mapping[str, object],
              label_coverage: LabelCoverage = None) -> Resource:
    """Map an approved object using account, API resource, scope and name, preserving the object UID."""
    key = request.resource
    metadata = {'name': str, 'uid': str, 'namespace': str}
    if key in LABELED:
        metadata['labels'] = LABELS
    if key == _PODS:
        metadata['ownerReference'] = _OWNER_REFERENCE
    _, fields = RESOURCE_FIELDS[key]
    _validate(item, {'metadata': metadata, 'apiVersion': str, **fields})
    meta = item.get('metadata', {})
    name, uid = meta.get('name', ''), meta.get('uid', '')
    api_version = group_version(key.group)
    if not _valid_identity(key, name, uid) or meta.get('namespace') != request.namespace:
        raise InvalidProjection()
    if item.get('apiVersion', api_version) != api_version:
        raise InvalidProjection()
    within = ('namespaces', request.namespace) if request.namespace is not None else ()
    ref = ResourceRef(place, f'{key.group or "core"}/{key.name}', name, within)
    properties = {field: item[field] for field in fields if field in item}
    properties.update({'uid': uid, 'apiVersion': api_version})
    if request.namespace is not None:
        properties['namespace'] = request.namespace
    if key in LABELED:
        properties['labelCoverage'] = _label_coverage(meta.get('labels', {}), label_coverage)
    if 'ownerReference' in meta:
        properties['ownerReference'] = meta['ownerReference']
    return Resource(ref, name=name, tags=meta.get('labels'), properties=properties)


def _label_coverage(labels: Mapping, coverage: LabelCoverage) -> str | tuple[str, ...]:
    if not valid_label_coverage(coverage):
        raise InvalidProjection()
    if coverage == 'all':
        return coverage
    keys = coverage or frozenset()
    if not keys.issuperset(labels):
        raise InvalidProjection()
    return tuple(sorted(keys))


def _valid_identity(key: ApiResource, name: str, uid: str) -> bool:
    if not all((name, uid, name.isprintable(), uid.isprintable())) or name in ('.', '..') or '/' in name or '%' in name:
        return False
    if key == _NAMESPACES:
        try:
            collection_path(ApiResource('', 'pods'), name)
        except SessionError:
            return False
    return True


def _validate(value: object, schema: object) -> None:
    if schema is LABELS:
        if not isinstance(value, Mapping) or not all(type(k) is type(v) is str for k, v in value.items()):
            raise InvalidProjection()
    elif isinstance(schema, dict):
        _fields(value, schema)
    elif type(schema) is tuple and len(schema) == 1:
        if type(value) not in (tuple, list):
            raise InvalidProjection()
        for entry in value:
            _validate(entry, schema[0])
    elif not _matches_scalar(value, schema):
        raise InvalidProjection()


def _matches_scalar(value: object, schema: object) -> bool:
    if isinstance(schema, frozenset):
        return type(value) is str and value in schema
    return type(value) in (schema if type(schema) is tuple else (schema,))


def _fields(value: object, schema: dict) -> None:
    if not isinstance(value, Mapping) or any(key not in schema for key in value):
        raise InvalidProjection()
    for key, entry in value.items():
        _validate(entry, schema[key])
