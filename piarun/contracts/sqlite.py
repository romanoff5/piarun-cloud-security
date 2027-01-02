"""Results in an SQLite file: one row with name and JSON for each top-level field."""
from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
import contextlib
from dataclasses import dataclass
from pathlib import Path
import sqlite3
from typing import Any

from piarun.contracts.checks import SchemaError, typed
from piarun.contracts.files import check_size, replace_file
from piarun.contracts.json_text import COMPACT, Limits, dump, has_more_values, parse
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


def _value(value: Any, limits: Limits, key: str, *, node_limit: int | None = None) -> Any:
    if isinstance(value, bytes) and value.startswith(START):
        return old_value(value, key, node_limit=node_limit)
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


@dataclass(frozen=True, slots=True)
class SqliteResultLimits:
    """Bounds for one report and for every field decoded by the viewer."""

    report: Limits = Limits(depth=96)
    field_bytes: int = 256 * 1024 * 1024  # 30,000 resources need 153 MB and 4.8 million values.
    field_nodes: int = 6_000_000
    # Of reports from before 2026-12-24. One byte of them can make a whole list.
    old_field_bytes: int = 128 * 1024 * 1024
    old_field_nodes: int = 2_000_000


def _check_field(value: Any, limits: SqliteResultLimits, key: str) -> None:
    pending = [(value, 0)]
    remaining = limits.field_nodes - 1
    while pending:
        node, depth = pending.pop()
        if depth > limits.report.depth:
            raise SchemaError(key, 'exceeds the SQLite field depth limit')
        if isinstance(node, dict):
            node = node.values()
        elif not isinstance(node, list):
            continue
        remaining -= len(node)
        if remaining < 0:
            raise SchemaError(key, 'exceeds the SQLite field node limit')
        pending.extend((child, depth + 1) for child in node)


class SqliteResults(Mapping[str, Any]):
    """Top-level fields of one read-only SQLite result, decoded on demand."""

    def __init__(self, database: sqlite3.Connection, name: str, limits: SqliteResultLimits):
        self._database, self._name, self._limits = database, name, limits

    def __getitem__(self, key: str) -> Any:
        select = f'SELECT CASE WHEN length(CAST(value AS BLOB)) <= ? THEN value END FROM {TABLE} WHERE key = ? LIMIT 2'
        rows = self._database.execute(select, (self._limits.field_bytes, key)).fetchall()
        if not rows:
            raise KeyError(key)
        if len(rows) != 1:
            raise SchemaError(self._name, 'contains a duplicate field')
        raw = rows[0][0]
        if raw is None:
            raise SchemaError(key, 'missing value or exceeds the SQLite field size limit')
        nodes = self._limits.field_nodes
        if isinstance(raw, bytes):
            nodes = min(nodes, self._limits.old_field_nodes)
            if len(raw) > self._limits.old_field_bytes:
                raise SchemaError(key, 'exceeds the size limit for a field of an old report')
        elif isinstance(raw, str) and has_more_values(raw, nodes):
            raise SchemaError(key, 'exceeds the SQLite field node limit')
        value = _value(raw, self._limits.report, key, node_limit=nodes)
        _check_field(value, self._limits, key)
        return value

    def __iter__(self) -> Iterator[str]:
        for key, in self._database.execute(f'SELECT key FROM {TABLE}'):
            yield typed(key, str, self._name)

    def __len__(self) -> int:
        return self._database.execute(f'SELECT count(*) FROM {TABLE}').fetchone()[0]


@contextlib.contextmanager
def open_results(path: Path, limits: SqliteResultLimits = SqliteResultLimits()) -> Iterator[SqliteResults]:
    """Open a finalized report without creating SQLite journal sidecars."""
    path = path.resolve()
    check_size(path, limits.report)
    address = _archive_address(path)
    try:
        with contextlib.closing(sqlite3.connect(address, uri=True, timeout=2)) as database:
            database.execute('PRAGMA query_only = ON')
            database.execute('PRAGMA temp_store = MEMORY')
            database.execute('BEGIN')
            _check_table(database, path.name)
            yield SqliteResults(database, path.name, limits)
    except (sqlite3.Error, UnicodeDecodeError):
        raise SchemaError(path.name, 'not a readable SQLite database') from None


def _archive_address(path: Path) -> str:
    with path.open('rb') as source:
        wal_mode = source.read(20)[18:20] == b'\x02\x02'
    address = path.as_uri() + '?mode=ro'
    if not wal_mode:
        return address
    wal = path.with_name(path.name + '-wal')
    if wal.exists() and wal.stat().st_size:
        raise SchemaError(path.name, 'has an uncheckpointed SQLite journal; close the authoring application first')
    # A finalized WAL database can otherwise create journal sidecars even in read-only mode.
    return address + '&immutable=1'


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
