"""Conditions of rule files as objects."""
from __future__ import annotations

import dataclasses
from typing import Any

from piarun.model import freeze
from piarun.rules.files import RuleError, RuleFolder
from piarun.rules.macros import Arguments, included_file, replaced, with_arguments
from piarun.rules.operators import KNOWN
from piarun.rules.paths import ACCOUNT, Path, read_path, read_text
from piarun.rules.ranges import RangeFiles


GROUPS = ('and', 'or', 'not')
INCLUDED = 10  # How deep files may include others.


@dataclasses.dataclass(frozen=True, slots=True)
class Question:
    """One question. expected: a value, or a Text or list with Texts in which values are filled in for each item."""

    path: Path
    operator: str
    expected: Any


@dataclasses.dataclass(frozen=True, slots=True)
class Group:
    word: str
    parts: tuple[Question | Group, ...]


Condition = Question | Group
ALWAYS = Group('and', ())


def _expected(value: Any, file: str) -> Any:
    """Texts that ask for values are taken apart. Everything else is frozen."""
    if isinstance(value, str):
        text = read_text(value, file)
        return value if text.plain is not None and ACCOUNT not in value else text
    if isinstance(value, list):
        return tuple(_expected(item, file) for item in value)
    return freeze(value, 'expected value')


class ConditionReader:
    """Reads the conditions of one rule. messages: words that nobody knows. They do not stop the rule."""

    def __init__(self, files: RuleFolder, ranges: RangeFiles, arguments: Arguments) -> None:
        self.files, self.ranges, self.arguments = files, ranges, arguments
        self.messages: list[str] = []
        self._left = files.limits.parts

    def read(self, condition: Any, file: str, depth: int = 0) -> Condition:
        self._left -= 1
        if self._left < 0:
            raise RuleError(file, f'more than {self.files.limits.parts} conditions')
        if not isinstance(condition, list):
            raise RuleError(file, 'a condition is not a list')
        if not condition:
            return ALWAYS
        first = condition[0]
        if not isinstance(first, str):
            raise RuleError(file, 'a condition begins with neither a path nor a word')
        if first in GROUPS:
            return self._group(first, condition[1:], file, depth)
        if name := included_file(first):
            return self._included(name, condition[1:], file, depth)
        return self._test(condition, file)

    def _group(self, word: str, parts: list[Any], file: str, depth: int) -> Group:
        if word == 'or' and not parts or word == 'not' and len(parts) != 1:
            raise RuleError(file, f'"{word}" with {len(parts)} conditions')
        return Group(word, tuple(self.read(part, file, depth) for part in parts))

    def _included(self, name: str, rest: list[Any], file: str, depth: int) -> Condition:
        if depth >= INCLUDED:
            raise RuleError(file, 'files include each other too deeply')
        content = self.files.read(name)
        if not isinstance(content, dict) or 'conditions' not in content:
            raise RuleError(name, 'has no conditions')
        names, values, *_ = [*rest, None, None]
        conditions = with_arguments(content['conditions'], self.arguments, name)
        return self.read(replaced(conditions, names, values, file), name, depth + 1)

    def _test(self, condition: list[Any], file: str) -> Question:
        if len(condition) != 3 or not isinstance(condition[1], str):
            raise RuleError(file, 'a condition needs a path, an operator and a value')
        path, operator, expected = condition
        if operator not in KNOWN:
            self.messages.append(f'unknown operator {ascii(operator[:50])}')
        ranges = self.ranges.named(expected, file) if isinstance(expected, str) else None
        return Question(read_path(path, file), operator, ranges if ranges is not None else _expected(expected, file))
