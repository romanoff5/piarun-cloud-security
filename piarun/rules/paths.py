"""Paths and texts of rule files, taken apart once. Values that they ask for are filled in for each item."""
from __future__ import annotations

from collections.abc import Callable, Iterator
import dataclasses
from typing import Any

from piarun.rules.files import RuleError
from piarun.rules.reading import text_of


ANY = 'id'  # Every entry of an object, or every element of a list.
THIS = 'this'
VALUE_AT = '_GET_VALUE_AT_('
ACCOUNT = '_ACCOUNT_ID_'
NESTED = 20  # How deep one _GET_VALUE_AT_ may be inside of another.


@dataclasses.dataclass(frozen=True, slots=True)
class Path:
    """Names joined by dots. whole: a dot at the end, which asks for the object and not for its name."""

    parts: tuple[Text, ...]
    whole: bool = False


@dataclasses.dataclass(frozen=True, slots=True)
class Text:
    """A text in which paths stand for values. plain: the text itself if it asks for no value."""

    pieces: tuple[str | Path, ...]
    plain: str | None = None

    def __post_init__(self) -> None:
        if all(isinstance(piece, str) for piece in self.pieces):
            object.__setattr__(self, 'plain', ''.join(str(piece) for piece in self.pieces))

    def filled(self, look: Callable[[Path], Any]) -> str:
        """The text with the values that look() gives."""
        return ''.join(piece if isinstance(piece, str) else text_of(look(piece)) for piece in self.pieces)


def _closing(text: str, start: int, file: str) -> int:
    """The position of the bracket that closes the one before start."""
    depth = 1
    for place in range(start, len(text)):
        depth += {'(': 1, ')': -1}.get(text[place], 0)
        if depth == 0:
            return place
    raise RuleError(file, f'a bracket of {VALUE_AT}) is missing')


def _pieces(text: str, file: str, depth: int) -> Iterator[str | Path]:
    if depth > NESTED:
        raise RuleError(file, f'{VALUE_AT}) is nested too deeply')
    place = 0
    while (found := text.find(VALUE_AT, place)) >= 0:
        if found > place:
            yield text[place:found]
        start = found + len(VALUE_AT)
        place = _closing(text, start, file) + 1
        yield read_path(text[start:place - 1], file, depth + 1)
    if place < len(text):
        yield text[place:]


def read_text(text: str, file: str, depth: int = 0) -> Text:
    return Text(tuple(_pieces(text, file, depth)))


def read_path(text: str, file: str, depth: int = 0) -> Path:
    """Dots inside of _GET_VALUE_AT_( ) belong to the inner path."""
    parts: list[list[str | Path]] = [[]]
    for piece in _pieces(text, file, depth):
        if isinstance(piece, Path):
            parts[-1].append(piece)
            continue
        first, *others = piece.split('.')
        parts[-1] += [first] if first else []
        parts += [[name] if name else [] for name in others]
    whole = len(parts) > 1 and not parts[-1]
    parts = parts[:-1] if whole else parts
    if not all(parts):
        raise RuleError(file, 'a path has an empty name')
    return Path(tuple(Text(tuple(part)) for part in parts), whole)


def read_plain_path(text: Any, file: str) -> tuple[str, ...]:
    """The path of a rule. It is the same for every item, so it cannot ask for a value."""
    if not isinstance(text, str):
        raise RuleError(file, 'path is not a text')
    names = [part.plain for part in read_path(text, file).parts]
    if None in names:
        raise RuleError(file, f'the path of a rule cannot have {VALUE_AT})')
    return tuple(name for name in names if name is not None)
