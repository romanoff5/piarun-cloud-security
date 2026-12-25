"""What a file says beyond the model: the difference between the file and what the model alone would write.

Added: a field that the model does not know. It is written back at its place. Corrected: the file says something else than
the model computes. The file's words are written back as long as the model still computes the same. After a change, the
model wins.
"""
from __future__ import annotations

from collections.abc import Iterator
import dataclasses
from typing import Any


MISSING: Any = type('Missing', (), {'__repr__': lambda self: 'MISSING', '__reduce__': lambda self: 'MISSING'})()


@dataclasses.dataclass(frozen=True, slots=True)
class Added:
    value: Any


@dataclasses.dataclass(frozen=True, slots=True)
class Corrected:
    computed: Any
    saved: Any


@dataclasses.dataclass(frozen=True, slots=True)
class Inside:
    parts: dict[Any, Any]


def _copy(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _copy(item) for key, item in value.items()}
    return [_copy(item) for item in value] if isinstance(value, list) else value


def _in_object(computed: dict[str, Any], saved: dict[str, Any]) -> Inside | None:
    parts = {key: difference(computed.get(key, MISSING), saved.get(key, MISSING)) for key in {**saved, **computed}}
    parts = {key: part for key, part in parts.items() if part is not None}
    return Inside(parts) if parts else None


def _in_list(computed: list[Any], saved: list[Any]) -> Inside | Corrected | None:
    """Element by element only if fields were added. Otherwise the elements may be others, and positions mean nothing."""
    parts = {place: part for place, pair in enumerate(zip(computed, saved)) if (part := difference(*pair)) is not None}
    if len(computed) != len(saved) or any(corrections(part) for part in parts.values()):
        return Corrected(_copy(computed), _copy(saved))
    return Inside(parts) if parts else None


def difference(computed: Any, saved: Any) -> Added | Corrected | Inside | None:
    """None if both are the same. 1, 1.0 and true are different values."""
    if computed is MISSING:
        return Added(_copy(saved))
    if type(computed) is type(saved) and isinstance(computed, dict):
        return _in_object(computed, saved)
    if type(computed) is type(saved) and isinstance(computed, list):
        return _in_list(computed, saved)
    if type(computed) is type(saved) and computed == saved:
        return None
    return Corrected(_copy(computed), _copy(saved))


def _restore_inside(computed: Any, patch: Inside) -> Any:
    if isinstance(computed, list):
        return [restore(item, patch.parts.get(place)) for place, item in enumerate(computed)]
    if not isinstance(computed, dict):
        return computed
    restored = dict(computed)
    for key, part in patch.parts.items():
        value = restore(computed.get(key, MISSING), part)
        if value is MISSING:
            restored.pop(key, None)
        else:
            restored[key] = value
    return restored


def restore(computed: Any, patch: Added | Corrected | Inside | None) -> Any:
    """The words of the file, wherever the model has not changed. The value can be MISSING."""
    if isinstance(patch, Inside):
        return _restore_inside(computed, patch)
    if isinstance(patch, Added):
        return _copy(patch.value) if computed is MISSING else computed
    if isinstance(patch, Corrected) and computed is not MISSING and difference(computed, patch.computed) is None:
        return patch.saved if patch.saved is MISSING else _copy(patch.saved)
    return computed


def corrections(patch: Any, path: tuple[Any, ...] = ()) -> list[tuple[tuple[Any, ...], Any, Any]]:
    """(path, computed, saved) for each place where file and model disagree."""
    return list(_corrections(patch, path))


def _corrections(patch: Any, path: tuple[Any, ...]) -> Iterator[tuple[tuple[Any, ...], Any, Any]]:
    if isinstance(patch, Corrected):
        yield path, patch.computed, patch.saved
    elif isinstance(patch, Inside):
        for key, part in patch.parts.items():
            yield from _corrections(part, (*path, key))


def without(patch: Any, path: tuple[str, ...]) -> Any:
    """The same difference without the part at a path."""
    if not isinstance(patch, Inside) or path[0] not in patch.parts:
        return patch
    first, *rest = path
    parts = dict(patch.parts)
    if rest:
        parts[first] = without(parts[first], tuple(rest))
    else:
        del parts[first]
    return Inside(parts)
