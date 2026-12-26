"""Arguments, included conditions and lists of address ranges in rule files."""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
import re
from typing import Any

from piarun.rules.files import RuleError


ARGUMENT = re.compile(r'_ARG_([0-9]{1,3})_')
WITHOUT_DOTS = re.compile(r'_STRIPDOTS_\(([^()]*)\)')
INCLUDE = re.compile(r'_INCLUDE_\((.*)\)', re.DOTALL)
RANGES = re.compile(r'_IP_RANGES_FROM_FILE_\(([^,()]*),(.*)\)', re.DOTALL)
PLACEHOLDER = '_LIST_('
LONGEST = 2 ** 24  # Characters of one text after its arguments are filled in.
Arguments = Sequence[Any]


def mapped(value: Any, change: Callable[[str], Any]) -> Any:
    """The same value with every text in it changed. Names in objects stay texts."""
    if isinstance(value, str):
        return change(value)
    if isinstance(value, list):
        return [mapped(item, change) for item in value]
    if isinstance(value, dict):
        return {str(change(name)): mapped(item, change) for name, item in value.items()}
    return value


def _argument(arguments: Arguments, number: int) -> Any:
    return arguments[number] if number < len(arguments) and arguments[number] is not None else ''


def with_arguments(value: Any, arguments: Arguments, file: str) -> Any:
    """An argument that is a list stays one where it is the whole text. One that is missing is empty."""
    longest = max((len(str(argument)) for argument in arguments), default=0)

    def fill(text: str) -> Any:
        if alone := ARGUMENT.fullmatch(text):
            return _argument(arguments, int(alone[1]))
        if len(text) + text.count('_ARG_') * longest > LONGEST:
            raise RuleError(file, 'a text is too long with its arguments')
        return ARGUMENT.sub(lambda found: str(_argument(arguments, int(found[1]))), text)

    return mapped(value, fill)


def rule_id(key: str) -> str:
    """The ID that a key makes, after the arguments are filled in. A key can be written like a file name."""
    return WITHOUT_DOTS.sub(lambda found: found[1].replace('.', ''), key).removesuffix('.json')


def included_file(first: str) -> str | None:
    found = INCLUDE.fullmatch(first)
    return found[1].strip() if found else None


def replaced(conditions: Any, names: Any, values: Any, file: str) -> Any:
    """Included conditions with the names of the file replaced by what the rule gives for them."""
    names, values = names or [], values or []
    if not (isinstance(names, list) and isinstance(values, list) and len(names) == len(values)
            and all(isinstance(text, str) and text for text in names + values)):
        raise RuleError(file, 'an included file needs one value for each name')
    pairs: Mapping[str, str] = dict(zip(names, values))
    if not pairs:
        return conditions
    pattern = re.compile('|'.join(map(re.escape, sorted(pairs, key=len, reverse=True))))
    return mapped(conditions, lambda text: pattern.sub(lambda found: pairs[found[0]], text))
