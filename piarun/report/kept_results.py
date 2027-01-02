"""Decoded fields of one SQLite report, kept between the requests of its viewer.

The field "services" has nearly the whole report. Decoding it takes as long as reading the report, so it happens once and not for
every request. Limits and checks are those of open_results, and a changed file is read again. All kept fields together have the limit of
one field: a real report has nearly everything in "services", and a hostile one could fill the memory with many fields.
"""
from collections.abc import Callable, Iterator, Mapping
import contextlib
from pathlib import Path
from threading import RLock
from typing import Any

from piarun.contracts.checks import SchemaError
from piarun.contracts.json_text import count_values
from piarun.contracts.sqlite import SqliteResultLimits, open_results


class _Fields(dict[str, Any]):
    """The decoded fields, and how many values more they can have."""

    def __init__(self, left: int):
        super().__init__()
        self.left = left

    def keep(self, key: str, value: Any) -> None:
        number = count_values(value)
        if number > self.left:
            raise SchemaError(key, 'the report has more values than its fields can have together')
        self.left -= number
        self[key] = value


class _Kept(Mapping[str, Any]):
    """The fields of an open report. Nobody changes a value: other requests read the same one."""

    def __init__(self, results: Mapping[str, Any], fields: _Fields, lock: RLock):
        self._results, self._fields, self._lock = results, fields, lock

    def __getitem__(self, key: str) -> Any:
        with self._lock:  # Two requests at the same time decode a field once.
            if key not in self._fields:
                self._fields.keep(key, self._results[key])
            return self._fields[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._results)

    def __len__(self) -> int:
        return len(self._results)


class KeptResults:
    """Opens a report like open_results(path), from any thread."""

    def __init__(self, read: Callable[[Path], contextlib.AbstractContextManager[Mapping[str, Any]]] = open_results,
                 values: int = SqliteResultLimits().field_nodes):
        self._read, self._values, self._lock = read, values, RLock()
        self._version: tuple[Path, int, int, int] | None = None
        self._fields = _Fields(values)

    def _fields_of(self, path: Path) -> _Fields:
        status = path.stat()  # Before the file is opened: a file that is replaced in between is read again next time.
        version = path, status.st_ino, status.st_size, status.st_mtime_ns
        with self._lock:
            if version != self._version:
                self._version, self._fields = version, _Fields(self._values)
            return self._fields

    @contextlib.contextmanager
    def __call__(self, path: Path) -> Iterator[Mapping[str, Any]]:
        fields = self._fields_of(path)
        with self._read(path) as results:
            yield _Kept(results, fields, self._lock)
