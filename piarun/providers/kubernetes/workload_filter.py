"""Derive the approved evidence of a Pod specification. The values it comes from are not kept."""

from __future__ import annotations

from collections.abc import Iterator, Mapping

from piarun.providers.kubernetes.raw_objects import InvalidObject, listed, only_source, part


_CONTAINERS = ('containers', 'initContainers', 'ephemeralContainers')
_PROBES = ('livenessProbe', 'readinessProbe', 'startupProbe')
_HOOKS = ('preStop', 'postStart')
_HANDLERS = ('httpGet', 'tcpSocket')
_VOLUME_FIELDS = frozenset({'name'})


def pod_evidence(spec: Mapping) -> dict:
    """The specification with its derived fields. The caller still has to select the approved fields from it."""
    evidence = {**spec, 'securityContext': _security(spec)}
    for category in _CONTAINERS:
        if spec.get(category) is not None:
            evidence[category] = [_container(entry) for entry in listed(spec, category)]
    if spec.get('volumes') is not None:
        evidence['volumes'] = [_volume(entry) for entry in listed(spec, 'volumes')]
    return evidence


def image_evidence(reference: object) -> dict | None:
    """Registry, repository and digest, split where container runtimes split them."""
    if reference is None:
        return None
    if type(reference) is not str:
        raise InvalidObject
    name, _, digest = reference.partition('@')
    first, slash, rest = name.partition('/')
    named = bool(slash) and ('.' in first or ':' in first or first == 'localhost' or first.lower() != first)
    path = rest if named else name
    folder, slash, last = path.rpartition('/')
    return {'registry': first if named else None, 'repository': folder + slash + last.partition(':')[0], 'digest': digest or None}


def _container(container: Mapping) -> dict:
    return {**container, 'image': image_evidence(container.get('image')), 'securityContext': _security(container),
            'secretReferences': list(_environment(container)), 'hostOverrides': list(_hosts(container))}


def _security(owner: Mapping) -> dict | None:
    if owner.get('securityContext') is None:
        return None
    context = part(owner, 'securityContext')
    if context.get('seLinuxOptions') is None:
        return dict(context)
    label = part(context, 'seLinuxOptions')
    return {**context, 'seLinuxOptions': {'type': label.get('type'), 'userSet': bool(label.get('user')),
                                          'roleSet': bool(label.get('role')), 'levelSet': bool(label.get('level'))}}


def _environment(container: Mapping) -> Iterator[dict]:
    for variable in listed(container, 'env'):
        source = part(variable, 'valueFrom')
        if source.get('secretKeyRef') is not None:
            yield {**_reference(part(source, 'secretKeyRef')), 'key': part(source, 'secretKeyRef').get('key'),
                   'source': 'secretKeyRef'}
    for source in listed(container, 'envFrom'):
        if source.get('secretRef') is not None:
            yield {**_reference(part(source, 'secretRef')), 'source': 'envFrom'}


def _hosts(container: Mapping) -> Iterator[dict]:
    owners = [(name, part(container, name)) for name in _PROBES]
    owners += [(f'lifecycle.{name}', part(container, 'lifecycle', name)) for name in _HOOKS]
    for hook, owner in owners:
        for handler in _HANDLERS:
            if part(owner, handler).get('host'):
                yield {'hook': hook, 'field': f'{handler}.host'}


def _volume(volume: Mapping) -> dict:
    secrets, tokens = [], []
    if volume.get('secret') is not None:
        secrets.append(_mounted(part(volume, 'secret'), 'secretName'))
    for source in listed(part(volume, 'projected'), 'sources'):
        if source.get('secret') is not None:
            secrets.append(_mounted(part(source, 'secret'), 'name'))
        if source.get('serviceAccountToken') is not None:
            token = part(source, 'serviceAccountToken')
            # Who added the token is not visible in a live Pod, so the origin stays open.
            tokens.append({'audienceClass': token.get('audience'), 'expirationSeconds': token.get('expirationSeconds')})
    return {'name': volume.get('name'), 'sourceType': only_source(volume, _VOLUME_FIELDS), 'secretReferences': secrets,
            'serviceAccountTokens': tokens}


def _mounted(secret: Mapping, name: str) -> dict:
    return {**_reference(secret), 'name': secret.get(name), 'keys': [item.get('key') for item in listed(secret, 'items')]}


def _reference(secret: Mapping) -> dict:
    return {'name': secret.get('name'), 'optional': secret.get('optional')}
