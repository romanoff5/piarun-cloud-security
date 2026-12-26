"""Rule files as input from outside: which files there are, how large they may be, and what is wrong with them."""
from __future__ import annotations

from collections.abc import Iterable
import dataclasses
import json
import math
from pathlib import Path
from typing import Any


class RuleError(ValueError):
    """Something in a rule file or ruleset that cannot be used. file: its name in the folder. problem: what is wrong."""

    def __init__(self, file: str, problem: str) -> None:
        self.file, self.problem = file, problem
        super().__init__(f'{ascii(file)[1:-1]}: {problem}')


@dataclasses.dataclass(frozen=True, slots=True)
class RuleLimits:
    """Protection against exhaustion. A file above a limit is refused as a whole.

    size: bytes; the largest file of the product, a list of address ranges, has 1.5 MB. depth: levels. files: in one folder.
    parts: conditions of one rule with everything that it includes.
    """

    size: int = 2 ** 24
    depth: int = 50
    files: int = 20_000
    parts: int = 10_000


def _constant(name: str) -> None:
    raise ValueError(f'{name} is not JSON')


def _number(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):
        raise ValueError('a number is too large')
    return value


def _check_depth(value: Any, depth: int, file: str) -> None:
    level = [value]
    while level:
        if depth < 0:
            raise RuleError(file, 'too many levels')
        depth -= 1
        level = [child for node in level if isinstance(node, (dict, list))
                 for child in (node.values() if isinstance(node, dict) else node)]


def parse(text: str, file: str, limits: RuleLimits = RuleLimits()) -> Any:
    """JSON of a rule file. If a name occurs twice in an object, the last one counts."""
    try:
        value = json.loads(text, parse_constant=_constant, parse_float=_number)
    except json.JSONDecodeError as error:
        raise RuleError(file, f'no JSON at line {error.lineno}, column {error.colno}') from None
    except RecursionError:
        raise RuleError(file, 'too many levels') from None
    except ValueError as error:
        raise RuleError(file, str(error).partition(';')[0]) from None
    _check_depth(value, limits.depth, file)
    return value


class RuleFolder:
    """JSON files below some folders. They are listed once, and only what is in the list is ever opened.

    So a name in a rule, such as ../../other.json, is a name that is not in the list, and never a path. If two folders have a
    file of the same name, the first folder counts.
    """

    def __init__(self, folders: Iterable[Path], limits: RuleLimits = RuleLimits()) -> None:
        self.limits = limits
        self._files: dict[str, Path] = {}
        for folder in folders:
            root = folder.resolve()
            for path in sorted(root.rglob('*.json')):
                if path.is_file() and path.resolve().is_relative_to(root):  # A link can lead elsewhere.
                    self._files.setdefault(path.relative_to(root).as_posix(), path)
                if len(self._files) > limits.files:
                    raise RuleError(folder.name, f'more than {limits.files} files')

    def __contains__(self, name: str) -> bool:
        return name in self._files

    def names(self) -> tuple[str, ...]:
        return tuple(self._files)

    def read(self, name: str) -> Any:
        if name not in self._files:
            raise RuleError(name, 'there is no such file')
        path = self._files[name]
        try:
            if path.stat().st_size > self.limits.size:
                raise RuleError(name, f'larger than {self.limits.size} bytes')
            text = path.read_text(encoding='utf-8-sig')
        except OSError as error:
            raise RuleError(name, f'cannot be read ({type(error).__name__})') from None
        except UnicodeDecodeError:
            raise RuleError(name, 'is not UTF-8') from None
        return parse(text, name, self.limits)
