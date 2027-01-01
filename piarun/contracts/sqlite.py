"""Results in an SQLite file: one row with name and JSON for each top-level field."""
from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
import contextlib
from pathlib import Path
import sqlite3
from typing import Any

from piarun.contracts.checks import SchemaError, typed
from piarun.contracts.files import check_size, replace_file
from piarun.contracts.json_text import COMPACT, Limits, check_depth, dump, parse
from piarun.contracts.old_values import START, old_value
from piarun.contracts.schema_1 import Carried, Saved, from_schema_1, to_schema_1
from piarun.model import Results


TABLE = 'unnamed'
COLUMNS = ['key', 'value']


def _check_table(database: sqlite3.Connection, name: str) -> None:
    """The rows of a plain table. A view, a virtual table or a computed column could run code or produce endless data."""
    database.execute('PRAGMA trusted_schema = OFF')
    plain = database.execute("SELECT count(*) FROM sqlite_master WHERE type = 'table' AND name = ? AND rootpage > 0",
                             (TABLE,)).fetchone()[0]
    columns = [(row[1], row[6]) for row in database.execute(f'PRAGMA table_xinfo({TABLE})')]
    if plain != 1 or columns != [(column, 0) for column in COLUMNS]:
        raise SchemaError(name, 'has not the table of a results file')


def _value(value: Any, limits: Limits, key: str) -> Any:
    if isinstance(value, bytes) and value.startswith(START):
        return old_value(value, key)
    return parse(typed(value, str, key), limits, key)


def _payload(connect: Callable[[], sqlite3.Connection], name: str, limits: Limits) -> dict[str, Any]:
    try:
        with contextlib.closing(connect()) as database:
            _check_table(database, name)
            rows = database.execute(f'SELECT key, value FROM {TABLE}').fetchall()
    except (sqlite3.Error, UnicodeDecodeError):
        raise SchemaError(name, 'not a readable SQLite database') from None
    payload: dict[str, Any] = {}
    for key, value in rows:
        if typed(key, str, f'{name}: key') in payload:
            raise SchemaError(key, 'occurs twice')
        payload[key] = _value(value, limits, key)
    return payload


def sqlite_payload(content: bytes, name: str, limits: Limits) -> dict[str, Any]:
    """The object in the bytes of a database. name: of the file, for messages."""
    def connect() -> sqlite3.Connection:
        database = sqlite3.connect(':memory:')
        try:
            database.deserialize(content)
        except BaseException:
            database.close()
            raise
        return database

    return _payload(connect, name, limits)


def read_sqlite(path: Path, limits: Limits = Limits()) -> Saved:
    check_size(path, limits)
    address = path.resolve().as_uri() + '?mode=ro'
    return from_schema_1(_payload(lambda: sqlite3.connect(address, uri=True), path.name, limits), limits)


class SqliteResults(Mapping[str, Any]):
    """Top-level fields of one read-only SQLite result, decoded on demand."""

    def __init__(self, database: sqlite3.Connection, name: str, limits: Limits):
        self._database, self._name, self._limits = database, name, limits

    def __getitem__(self, key: str) -> Any:
        rows = self._database.execute(f'SELECT value FROM {TABLE} WHERE key = ? LIMIT 2', (key,)).fetchall()
        if not rows:
            raise KeyError(key)
        if len(rows) != 1:
            raise SchemaError(self._name, 'contains a duplicate field')
        value = _value(rows[0][0], self._limits, key)
        check_depth(value, self._limits, key)
        return value

    def __iter__(self) -> Iterator[str]:
        for key, in self._database.execute(f'SELECT key FROM {TABLE}'):
            yield typed(key, str, self._name)

    def __len__(self) -> int:
        return self._database.execute(f'SELECT count(*) FROM {TABLE}').fetchone()[0]


@contextlib.contextmanager
def open_results(path: Path, limits: Limits = Limits()) -> Iterator[SqliteResults]:
    """Open one read transaction without materializing the report."""
    check_size(path, limits)
    address = path.resolve().as_uri() + '?mode=ro'
    try:
        with contextlib.closing(sqlite3.connect(address, uri=True, timeout=2)) as database:
            database.execute('PRAGMA query_only = ON')
            database.execute('PRAGMA temp_store = MEMORY')
            database.execute('BEGIN')
            _check_table(database, path.name)
            yield SqliteResults(database, path.name, limits)
    except (sqlite3.Error, UnicodeDecodeError):
        raise SchemaError(path.name, 'not a readable SQLite database') from None


def write_sqlite(path: Path, results: Results, carried: Carried | None = None) -> None:
    replace_file(path, sqlite_writer(to_schema_1(results, carried)))


def sqlite_writer(payload: dict[str, Any]) -> Callable[[Path], None]:
    """Fills a new database with an object. A value that JSON does not have is an error now, before there is a file."""
    rows = [(key, dump(payload[key], COMPACT)) for key in sorted(payload)]
    return lambda target: _write(target, rows)


def _write(target: Path, rows: list[tuple[str, str]]) -> None:
    with contextlib.closing(sqlite3.connect(target)) as database, database:
        database.execute(f'CREATE TABLE "{TABLE}" (key TEXT PRIMARY KEY, value BLOB)')
        database.executemany(f'INSERT INTO "{TABLE}" VALUES (?, ?)', rows)
