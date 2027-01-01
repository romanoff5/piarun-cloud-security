"""Decoded fields of one SQLite report, kept between the requests of its viewer.

The field "services" has nearly the whole report. Decoding it takes as long as reading the report, so it happens once and not for
every request. Limits and checks are those of open_results, and a changed file is read again.
"""
from collections.abc import Callable, Iterator, Mapping
import contextlib
from pathlib import Path
from threading import RLock
from typing import Any

from piarun.contracts.sqlite import open_results


class _Kept(Mapping[str, Any]):
    """The fields of an open report. Nobody changes a value: other requests read the same one."""

    def __init__(self, results: Mapping[str, Any], fields: dict[str, Any], lock: RLock):
        self._results, self._fields, self._lock = results, fields, lock

    def __getitem__(self, key: str) -> Any:
        with self._lock:  # Two requests at the same time decode a field once.
            if key not in self._fields:
                self._fields[key] = self._results[key]
            return self._fields[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._results)

    def __len__(self) -> int:
        return len(self._results)


class KeptResults:
    """Opens a report like open_results(path), from any thread."""

    def __init__(self, read: Callable[[Path], contextlib.AbstractContextManager[Mapping[str, Any]]] = open_results):
        self._read, self._lock = read, RLock()
        self._version: tuple[Path, int, int, int] | None = None
        self._fields: dict[str, Any] = {}

    def _fields_of(self, path: Path) -> dict[str, Any]:
        status = path.stat()  # Before the file is opened: a file that is replaced in between is read again next time.
        version = path, status.st_ino, status.st_size, status.st_mtime_ns
        with self._lock:
            if version != self._version:
                self._version, self._fields = version, {}
            return self._fields

    @contextlib.contextmanager
    def __call__(self, path: Path) -> Iterator[Mapping[str, Any]]:
        fields = self._fields_of(path)
        with self._read(path) as results:
            yield _Kept(results, fields, self._lock)
