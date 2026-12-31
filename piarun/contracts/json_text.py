"""JSON from untrusted files, and JSON for them."""
from __future__ import annotations

import dataclasses
import datetime
import json
import math
from typing import Any

from piarun.contracts.checks import SchemaError
from piarun.model import FrozenMap, Marker


SPACED, COMPACT = (',', ': '), (',', ':')  # Between two values, and between a name and its value.


@dataclasses.dataclass(frozen=True, slots=True)
class Limits:
    """Protection against exhaustion. A file above a limit is refused as a whole and never cut.

    size: bytes. A scan with 100,000 resources needs some hundred MiB. depth: levels; generated reports have up to 17.
    """

    size: int = 2 ** 30
    depth: int = 100


def check_depth(value: Any, limits: Limits, where: str) -> None:
    """Without recursion, so that the value cannot exhaust the stack."""
    level, depth = [value], 0
    while level:
        depth += 1
        if depth > limits.depth + 1:
            raise SchemaError(where, f'more than {limits.depth} levels')
        level = [child for node in level if isinstance(node, (dict, list))
                 for child in (node.values() if isinstance(node, dict) else node)]


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('a name occurs twice in one object')
    return result


def _constant(name: str) -> None:
    raise ValueError(f'{name} is not JSON')


def _number(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):
        raise ValueError('a number is too large')
    return value


def parse(text: str, limits: Limits, where: str) -> Any:
    try:
        value = json.loads(text, object_pairs_hook=_object, parse_constant=_constant, parse_float=_number)
    except json.JSONDecodeError as error:
        raise SchemaError(where, f'not JSON at character {error.pos}') from None
    except RecursionError:
        raise SchemaError(where, f'more than {limits.depth} levels') from None
    except ValueError as error:
        raise SchemaError(where, str(error)) from None
    check_depth(value, limits, where)
    return value


def dump(value: Any, separators: tuple[str, str] = SPACED, indent: int | None = None) -> str:
    """ASCII with sorted names, so that equal content gives equal text. One line, or with an indent a line for each value."""
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=separators, indent=indent)


def thaw(value: Any) -> Any:
    """What a value of the model is in JSON. Schema 1 has no word for "absent"; there it is null, as for a value of null."""
    if isinstance(value, FrozenMap):
        return {key: thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [thaw(item) for item in value]
    if isinstance(value, Marker):
        return None if value is Marker.ABSENT else value.value
    return str(value) if isinstance(value, datetime.datetime) else value
