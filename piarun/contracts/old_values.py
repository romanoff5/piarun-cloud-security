"""Values of SQLite reports from before 2026-12-24. They were stored with pickle, which can run code when it is read.

So they are not read with pickle. This reader knows only the operations that make text, numbers, lists and objects, and has
nothing that finds a name or calls something. Every other operation is an error.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
import math
import pickletools
from typing import Any

from piarun.contracts.checks import SchemaError


START = b'\x80'  # Every such value begins with the number of its protocol.
MARK = object()
CONSTANTS: dict[str, Any] = {'NONE': None, 'NEWTRUE': True, 'NEWFALSE': False}
VALUES = {'BININT', 'BININT1', 'BININT2', 'LONG1', 'BINFLOAT', 'SHORT_BINUNICODE', 'BINUNICODE', 'BINUNICODE8'}
IGNORED = {'PROTO', 'FRAME', 'STOP'}
# A list can be used many times, so a short text could stand for endless data. More values than this are an error.
ALWAYS_ALLOWED, FOR_EACH_BYTE = 2_000_000, 8
# What the writer needs at most for one value: three things on the stack (the value, its name, a mark), and for the value and its
# name two notes, and two operations for the mark. SPARE: for the beginning and the end.
ON_STACK, OPERATIONS_FOR_ONE, SPARE = 3, 6, 64


class _Stack:
    """What the operations have made so far. memo: what a later operation can use again."""

    def __init__(self) -> None:
        self.values: list[Any] = []
        self.memo: dict[int, Any] = {}

    def since_mark(self) -> list[Any]:
        place = next(place for place in range(len(self.values) - 1, -1, -1) if self.values[place] is MARK)
        found = self.values[place + 1:]
        del self.values[place:]
        return found

    def extend(self, items: list[Any]) -> None:
        if type(self.values[-1]) is not list:
            raise ValueError('no list')
        self.values[-1].extend(items)

    def update(self, items: list[Any]) -> None:
        names = items[::2]
        if type(self.values[-1]) is not dict or len(items) % 2 or any(type(name) is not str for name in names):
            raise ValueError('no object with text as names')
        self.values[-1].update(zip(names, items[1::2]))

    def last(self, number: int) -> list[Any]:
        found = self.values[-number:]
        del self.values[-number:]
        return found


OPERATIONS: dict[str, Callable[[_Stack, Any], None]] = {
    'MARK': lambda stack, _: stack.values.append(MARK),
    'EMPTY_LIST': lambda stack, _: stack.values.append([]),
    'EMPTY_DICT': lambda stack, _: stack.values.append({}),
    'APPEND': lambda stack, _: stack.extend(stack.last(1)),
    'APPENDS': lambda stack, _: stack.extend(stack.since_mark()),
    'SETITEM': lambda stack, _: stack.update(stack.last(2)),
    'SETITEMS': lambda stack, _: stack.update(stack.since_mark()),
    'MEMOIZE': lambda stack, _: stack.memo.update({len(stack.memo): stack.values[-1]}),
    **{name: lambda stack, place: stack.memo.update({place: stack.values[-1]}) for name in ('BINPUT', 'LONG_BINPUT')},
    **{name: lambda stack, place: stack.values.append(stack.memo[place]) for name in ('BINGET', 'LONG_BINGET')}}
NOTING = {'MEMOIZE', 'BINPUT', 'LONG_BINPUT'}
MAKING = {*VALUES, *CONSTANTS, 'MARK', 'EMPTY_LIST', 'EMPTY_DICT', 'BINGET', 'LONG_BINGET'}


class _TooMany(Exception):
    """The bytes make more values than allowed."""


def _operations(content: bytes, limit: int) -> Iterator[tuple[str, Any]]:
    """Each operation with its argument. Stops before more than limit values exist, because one byte can make a list."""
    made = notes = 0
    for number, (operation, argument, _) in enumerate(pickletools.genops(content)):
        name = operation.name
        made += name in MAKING
        notes += name in NOTING
        if notes > made:
            raise ValueError('more notes than values')
        if made > ON_STACK * limit + SPARE or number > OPERATIONS_FOR_ONE * limit + SPARE:
            raise _TooMany
        yield name, argument


def _value(content: bytes, limit: int) -> Any:
    stack = _Stack()
    for name, argument in _operations(content, limit):
        if name in VALUES:
            stack.values.append(argument)
        elif name in CONSTANTS:
            stack.values.append(CONSTANTS[name])
        elif name not in IGNORED:
            OPERATIONS[name](stack, argument)
    if len(stack.values) != 1 or stack.values[0] is MARK:
        raise ValueError('not one value')
    return stack.values[0]


def _check_extent(value: Any, limit: int, where: str, limit_message: str) -> None:
    waiting, seen = [value], 0
    while waiting:
        node = waiting.pop()
        seen += 1
        if node is MARK or isinstance(node, float) and not math.isfinite(node):
            raise SchemaError(where, 'not the data of an old report')
        children = node.values() if isinstance(node, dict) else node if isinstance(node, list) else ()
        if seen + len(waiting) + len(children) > limit:
            raise SchemaError(where, limit_message)
        waiting.extend(children)


def old_value(content: bytes, where: str, *, node_limit: int | None = None) -> Any:
    """The data in the bytes. Raises SchemaError for everything else."""
    limit = max(ALWAYS_ALLOWED, FOR_EACH_BYTE * len(content)) if node_limit is None else node_limit
    message = 'not the data of an old report' if node_limit is None else 'exceeds the SQLite field node limit'
    try:
        value = _value(content, limit)
    except _TooMany:
        raise SchemaError(where, message) from None
    except (ValueError, KeyError, IndexError, StopIteration):  # The message could show a value, so it is not used.
        raise SchemaError(where, 'not the data of an old report') from None
    _check_extent(value, limit, where, message)
    return value
