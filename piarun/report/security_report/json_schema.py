"""Checks a value with the part of JSON Schema 2020-12 that schema-v1.json uses. A word that is not known here is an error."""
from __future__ import annotations

from collections.abc import Callable
import functools
import json
from pathlib import Path
import re
from typing import Any

from piarun.report.security_report.problems import ContractError


SCHEMA_FILE = Path(__file__).with_name('schema-v1.json')
TYPES: dict[str, Callable[[Any], bool]] = {
    'object': lambda value: isinstance(value, dict), 'array': lambda value: isinstance(value, list),
    'string': lambda value: isinstance(value, str), 'boolean': lambda value: isinstance(value, bool),
    'integer': lambda value: type(value) is int, 'null': lambda value: value is None}
NOTES = ('$schema', '$id', 'format')  # They check nothing. semantics.py checks times against the calendar.


@functools.cache
def _pattern(text: str) -> re.Pattern[str]:
    """In Python, "$" also matches before a line break at the end. In JSON Schema it does not."""
    return re.compile(text.removesuffix('$') + r'\Z' if text.endswith('$') else text)


def _properties(value: Any, wanted: dict[str, Any], where: str) -> None:
    for name, schema in wanted.items():
        if name in value:
            check(value[name], schema, f'{where}.{name}' if where else name)


def _items(value: Any, wanted: Any, where: str) -> None:
    for number, item in enumerate(value):
        check(item, wanted, f'{where}[{number}]')


def _any_of(value: Any, wanted: list[Any], where: str) -> None:
    """If nothing fits, the problem of the first form is the useful one: the others are null."""
    problems = []
    for schema in wanted:
        try:
            return check(value, schema, where)
        except ContractError as problem:
            problems.append(problem)
    raise problems[0]


INSIDE: dict[str, Callable[[Any, Any, str], None]] = {'properties': _properties, 'items': _items, 'anyOf': _any_of}
# word: (does the value satisfy it, the problem). The schema names a type first, so the value fits the word.
RULES: dict[str, tuple[Callable[[Any, Any], bool], str]] = {
    'type': (lambda value, wanted: TYPES[wanted](value), 'is not of type {}'),
    'const': (lambda value, wanted: value == wanted, 'is not {}'),
    'enum': (lambda value, wanted: value in wanted, 'is none of the allowed values'),
    'pattern': (lambda value, wanted: bool(_pattern(wanted).search(value)), 'has not the required form'),
    'minLength': (lambda value, wanted: len(value) >= wanted, 'is shorter than {} characters'),
    'maxLength': (lambda value, wanted: len(value) <= wanted, 'is longer than {} characters'),
    'minItems': (lambda value, wanted: len(value) >= wanted, 'has fewer than {} entries'),
    'maxItems': (lambda value, wanted: len(value) <= wanted, 'has more than {} entries'),
    'minimum': (lambda value, wanted: value >= wanted, 'is less than {}'),
    'maximum': (lambda value, wanted: value <= wanted, 'is more than {}'),
    'required': (lambda value, wanted: set(wanted) <= set(value), 'lacks a required field')}


def check(value: Any, schema: dict[str, Any], where: str) -> None:
    """Raise ContractError for the first thing that the schema does not allow."""
    for word in sorted(schema, key=lambda name: name != 'type'):
        wanted = schema[word]
        if word in RULES:
            fits, problem = RULES[word]
            if not fits(value, wanted):
                raise ContractError(where or 'file', problem.format(wanted))
        elif word == 'additionalProperties' and wanted is False:
            if set(value) - set(schema['properties']):
                raise ContractError(where or 'file', 'has a field that the contract does not know')
        elif word in INSIDE:
            INSIDE[word](value, wanted, where)
        elif word not in NOTES:
            raise ValueError(f'schema-v1.json: {word} is not supported')


@functools.cache
def schema_v1() -> dict[str, Any]:
    return json.loads(SCHEMA_FILE.read_text(encoding='utf-8'))
