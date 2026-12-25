"""Results in an SQLite file: one row with name and JSON for each top-level field."""
from __future__ import annotations

import contextlib
from pathlib import Path
import sqlite3
from typing import Any

from piarun.contracts.checks import SchemaError, typed
from piarun.contracts.files import check_size, replace_file
from piarun.contracts.json_text import Limits, dump, parse
from piarun.contracts.schema_1 import Carried, Saved, from_schema_1, to_schema_1
from piarun.model import Results


TABLE = 'unnamed'
COLUMNS = ['key', 'value']


def _rows(path: Path) -> list[tuple[Any, Any]]:
    """The rows of a plain table. A view, a virtual table or a computed column could run code or produce endless data."""
    with contextlib.closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)) as database:
        database.execute('PRAGMA trusted_schema = OFF')
        plain = database.execute("SELECT count(*) FROM sqlite_master WHERE type = 'table' AND name = ? AND rootpage > 0",
                                 (TABLE,)).fetchone()[0]
        columns = [(row[1], row[6]) for row in database.execute(f'PRAGMA table_xinfo({TABLE})')]
        if plain != 1 or columns != [(name, 0) for name in COLUMNS]:
            raise SchemaError(path.name, 'has not the table of a results file')
        return database.execute(f'SELECT key, value FROM {TABLE}').fetchall()


def read_sqlite(path: Path, limits: Limits = Limits()) -> Saved:
    check_size(path, limits)
    try:
        rows = _rows(path)
    except (sqlite3.Error, UnicodeDecodeError):
        raise SchemaError(path.name, 'not a readable SQLite database') from None
    payload: dict[str, Any] = {}
    for key, value in rows:
        if typed(key, str, f'{path.name}: key') in payload:
            raise SchemaError(key, 'occurs twice')
        payload[key] = parse(typed(value, str, key), limits, key)
    return from_schema_1(payload, limits)


def write_sqlite(path: Path, results: Results, carried: Carried | None = None) -> None:
    rows = [(key, dump(value)) for key, value in to_schema_1(results, carried).items()]
    replace_file(path, lambda target: _write(target, rows))


def _write(target: Path, rows: list[tuple[str, str]]) -> None:
    with contextlib.closing(sqlite3.connect(target)) as database, database:
        database.execute(f'CREATE TABLE "{TABLE}" (key TEXT PRIMARY KEY, value BLOB)')
        database.executemany(f'INSERT INTO "{TABLE}" VALUES (?, ?)', rows)
