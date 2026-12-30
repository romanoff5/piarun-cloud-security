"""Read historical envelopes without rewriting or interpreting them as modern findings."""

from __future__ import annotations

from pathlib import Path

from piarun.contracts.checks import SchemaError, required, typed
from piarun.contracts.files import check_size
from piarun.contracts.javascript import javascript_payload
from piarun.contracts.json_text import Limits, parse
from piarun.contracts.sqlite import sqlite_payload


def read_archive(path: Path, limits: Limits = Limits()) -> dict:
    """Return the data-only schema 0 or 1 envelope. Keep original IDs and absent fields untouched."""
    content = _read_bytes(path, limits)
    if path.suffix == '.js':
        value = javascript_payload(content, path.name, limits)
    elif path.suffix in ('.sqlite', '.db'):
        value = sqlite_payload(content, path.name, limits)
    elif path.suffix == '.json':
        value = parse(_text(content, path.name), limits, path.name)
    else:
        raise SchemaError(path.name, 'unsupported archive extension')
    required(value, {'services': dict}, path.name)
    version = typed(value.get('report_schema_version', 0), int, 'report_schema_version')
    if version not in (0, 1):
        raise SchemaError('report_schema_version', 'unsupported archive schema')
    return value


def read_archived_exceptions(path: Path, limits: Limits = Limits()) -> dict:
    """Return archived exception strings for display or review, without mapping them to another scan."""
    header, _, body = _text(_read_bytes(path, limits), path.name).partition('\n')
    if header.strip() != 'exceptions =':
        raise SchemaError(path.name, 'expected an archived exceptions file')
    value = typed(parse(body, limits, path.name), dict, path.name)
    for service in value.values():
        for entries in typed(service, dict, 'exceptions service').values():
            if not all(type(entry) is str for entry in typed(entries, list, 'exceptions list')):
                raise SchemaError('exceptions list', 'expected strings')
    return value


def _read_bytes(path: Path, limits: Limits) -> bytes:
    try:
        check_size(path, limits)
        with path.open('rb') as archive:
            data = archive.read(limits.size + 1)
    except OSError:
        raise SchemaError(path.name, 'archive cannot be read') from None
    if len(data) > limits.size:
        raise SchemaError(path.name, 'archive exceeds the byte limit')
    return data


def _text(content: bytes, label: str) -> str:
    try:
        return content.decode('utf-8')
    except UnicodeDecodeError:
        raise SchemaError(label, 'not UTF-8') from None
