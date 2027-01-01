"""Checks of projected registry, repository and digest declarations, without registry access."""

from __future__ import annotations

import ipaddress
import re

from piarun.rules.kubernetes.workload_evidence import ABSENT, Decision, Observation, decision, document, field, unknown
from piarun.rules.kubernetes.workload_profile import WorkloadProfile


_DNS_LABEL = r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?'
_REGISTRY = re.compile(rf'(?P<host>{_DNS_LABEL}(?:\.{_DNS_LABEL})*|\[[0-9a-f:.]+\])(?::(?P<port>[0-9]{{1,5}}))?')
_COMPONENT = r'[a-z0-9]+(?:(?:[._]|__|-+)[a-z0-9]+)*'
_REPOSITORY = re.compile(rf'{_COMPONENT}(?:/{_COMPONENT})*')
_DIGEST = re.compile(r'sha256:[a-f0-9]{64}')
_FORMER_NAMES = {'index.docker.io': 'docker.io'}  # Container runtimes read both as the same registry.


def validate_origins(profile: WorkloadProfile) -> None:
    if profile.default_registry is not None and _registry(profile.default_registry) is None:
        raise ValueError('The workload image profile requires a valid default registry.')
    for origin in profile.image_origins or ():
        canonical = _registry(origin.registry)
        valid_repository = origin.repository == '' or _repository(origin.repository)
        if canonical is None or canonical != origin.registry or canonical in _FORMER_NAMES or not valid_repository:
            raise ValueError('Image origin entries require a canonical registry and repository prefix.')


def immutable_image(observed: Observation) -> Decision:
    image = _image(observed)
    if image is None:
        return unknown('ImageCoordinatesUnavailable')
    registry, repository, digest = image
    values = {'registry': registry, 'repository': repository}
    if digest in (ABSENT, ''):
        return decision(False, digest=ABSENT, **values)
    valid = bool(_DIGEST.fullmatch(digest))
    return decision(valid, digest=digest if valid else 'invalid-or-unapproved', **values)


def image_origin(observed: Observation) -> Decision:
    image = _image(observed)
    if image is None:
        return unknown('ImageCoordinatesUnavailable')
    registry, repository, _ = image
    if registry is ABSENT:
        registry = _registry(observed.profile.default_registry)
    if registry is None or observed.profile.image_origins is None:
        return unknown('ImageOriginPolicyUnavailable', repository=repository)
    registry = _FORMER_NAMES.get(registry, registry)
    if registry == 'docker.io' and '/' not in repository:
        repository = f'library/{repository}'
    allowed = any(origin.registry == registry and _within(repository, origin.repository)
                  for origin in observed.profile.image_origins)
    return decision(allowed, registry=registry, repository=repository)


def _image(observed: Observation) -> tuple | None:
    image = document(observed.container.get('image', ABSENT))
    registry = field(image, 'registry', str)
    repository = field(image, 'repository', str)
    if not _repository(repository):
        return None
    if registry not in (ABSENT, ''):
        registry = _registry(registry)
        if registry is None:
            return None
    else:
        registry = ABSENT
    return registry, repository, field(image, 'digest', str)


def _within(repository: str, prefix: str) -> bool:
    return not prefix or repository == prefix or repository.startswith(f'{prefix}/')


def _repository(value: object) -> bool:
    return type(value) is str and len(value) <= 255 and bool(_REPOSITORY.fullmatch(value))


def _registry(value: object) -> str | None:
    if type(value) is not str or len(value) > 259 or not value.isascii():
        return None
    match = _REGISTRY.fullmatch(value.lower())
    if match is None:
        return None
    host, port = match['host'], match['port']
    if host.startswith('['):
        try:
            host = f'[{ipaddress.IPv6Address(host[1:-1]).compressed}]'
        except ValueError:
            return None
    if port is None:
        return host if '.' in host or host == 'localhost' or host.startswith('[') else None
    return f'{host}:{int(port)}' if 1 <= int(port) <= 65535 else None
