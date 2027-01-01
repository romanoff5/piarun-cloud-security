"""Results as the tree of data that a file has, for what works on the tree and not on the model.

The tree is that of the scanner, for every provider. from_schema_1 is stricter: it needs all fields that a rule uses.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from piarun.contracts.checks import VERSION, SchemaError, required, typed
from piarun.contracts.files import read_content
from piarun.contracts.javascript import exceptions_payload, javascript_payload
from piarun.contracts.json_text import Limits, check_depth, parse
from piarun.contracts.plain import plain
from piarun.contracts.schema_1 import SUCCESS
from piarun.contracts.sqlite import sqlite_payload


SQLITE_START = b'SQLite format 3\0'
SCHEMA = 'report_schema_version'
STATUS = {'status': str, 'complete': bool, 'issues': list}


def payload_in(content: bytes, name: str, limits: Limits) -> Any:
    """The tree in the bytes of a results file. The content tells the format, not the name of the file."""
    read = sqlite_payload if content.startswith(SQLITE_START) else javascript_payload
    return read(content, name, limits)


def schema_of(payload: dict[str, Any]) -> int:
    """0 or 1. A file without a version is older than the first version."""
    version = payload.get(SCHEMA, 0)
    if type(version) is not int or version not in (0, VERSION):
        raise SchemaError(f'results.{SCHEMA}', f'another version than 0 or {VERSION}')
    return version


def read_payload(path: Path, limits: Limits = Limits()) -> dict[str, Any]:
    """The tree of a .js or .db file, schema 0 or 1, as it is in the file. Raises SchemaError and OSError.

    A tree of schema 0 has no collection_status. Nobody knows what its scan did not see, so it is never complete.
    """
    payload = typed(payload_in(read_content(path, limits), path.name, limits), dict, 'results')
    schema_of(payload)
    check_depth(payload, limits, 'results')
    return payload


def read_bare_payload(path: Path, limits: Limits = Limits()) -> dict[str, Any]:
    """As read_payload, also for a file with the object alone, which some tools save. Raises SchemaError and OSError."""
    content = read_content(path, limits)
    if not content[:99].lstrip().startswith(b'{'):
        return read_payload(path, limits)
    try:
        payload = parse(content.decode('utf-8'), limits, path.name)
    except UnicodeDecodeError:
        raise SchemaError(path.name, 'not UTF-8') from None
    schema_of(payload)
    return payload


def read_exceptions(path: Path, limits: Limits = Limits()) -> dict[str, Any]:
    """{service: {rule: [item path]}} of a file that a user or a report has. Raises SchemaError and OSError."""
    return typed(exceptions_payload(read_content(path, limits), path.name, limits), dict, path.name)


def _check_claims(payload: dict[str, Any], unreadable: list[str]) -> None:
    """A result that lacks something must not say that it is complete."""
    status = required(payload.get('collection_status'), STATUS, 'collection_status')
    if (status['status'] == SUCCESS) != status['complete']:
        raise SchemaError('collection_status.complete', 'contradicts the status')
    if status['complete'] and status['issues']:
        raise SchemaError('collection_status.complete', 'contradicts the gaps that are listed')
    if status['complete'] and unreadable:
        raise SchemaError(unreadable[0], 'shows no fields, and the results claim to be complete')


def results_payload(collected: dict[str, Any]) -> dict[str, Any]:
    """The tree of schema 1 for collected data. Raises SchemaError for what must not or cannot be written."""
    unreadable: list[str] = []
    payload = plain(typed(collected, dict, 'results'), unreadable)
    _check_claims(payload, unreadable)
    return {**payload, SCHEMA: VERSION}
