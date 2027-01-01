"""Read objects of the Kubernetes API and keep the named fields only."""

from __future__ import annotations

from collections.abc import Iterator, Mapping

from piarun.providers.kubernetes.resource_fields import LABELS


class InvalidObject(ValueError):
    """An object does not have the shape of the API. The message never quotes it."""


def select(value: object, fields: object) -> object:
    """A new value with the named fields. A field that is null counts as absent, as it does for the API server."""
    if fields is LABELS:
        return {name: select(text, str) for name, text in _mapping(value).items()}
    if isinstance(fields, dict):
        source = _mapping(value)
        return {name: select(source[name], inner) for name, inner in fields.items() if source.get(name) is not None}
    if type(fields) is tuple and len(fields) == 1:
        return [select(entry, fields[0]) for entry in _list(value)]
    if isinstance(value, (Mapping, list)):
        raise InvalidObject
    return value


def part(value: Mapping, *names: str) -> Mapping:
    """The object below these names, or an empty one."""
    for name in names:
        inner = value.get(name)
        value = {} if inner is None else _mapping(inner)
    return value


def listed(value: Mapping, name: str) -> Iterator[Mapping]:
    """The objects of a list, which may be absent."""
    entries = value.get(name)
    return iter(()) if entries is None else map(_mapping, _list(entries))


def only_source(value: Mapping, other_fields: frozenset[str]) -> str | None:
    """The one field that names a source. None or several of them leave it open."""
    sources = [name for name, entry in value.items() if name not in other_fields and entry is not None]
    return sources[0] if len(sources) == 1 else None


def _mapping(value: object) -> Mapping:
    if not isinstance(value, Mapping):
        raise InvalidObject
    return value


def _list(value: object) -> list:
    if not isinstance(value, list):
        raise InvalidObject
    return value
