"""The data files of one report: their names, and writing them together."""
from __future__ import annotations

from collections.abc import Callable
import dataclasses
import enum
from pathlib import Path
from typing import Any

from piarun.contracts.files import replace_files
from piarun.contracts.javascript import EXCEPTIONS, RESULTS, javascript_writer
from piarun.contracts.payload import results_payload
from piarun.contracts.plain import plain
from piarun.contracts.sqlite import sqlite_writer


FOLDER = 'scoutsuite-results'


class Format(enum.Enum):
    """How the results are stored. The value is the ending of the file."""

    JAVASCRIPT = 'js'
    SQLITE = 'db'


@dataclasses.dataclass(frozen=True, slots=True)
class ScanFiles:
    """Where the files of the report with this name are. folder: the one with the page of the report."""

    folder: Path
    name: str

    def results(self, stored: Format) -> Path:
        return self.folder / FOLDER / f'scoutsuite_results_{self.name}.{stored.value}'

    @property
    def exceptions(self) -> Path:
        return self.folder / FOLDER / f'scoutsuite_exceptions_{self.name}.js'


def _results_writer(collected: dict[str, Any], stored: Format) -> Callable[[Path], None]:
    payload = results_payload(collected)
    return sqlite_writer(payload) if stored is Format.SQLITE else javascript_writer(RESULTS, payload)


def write_scan(files: ScanFiles, collected: dict[str, Any], exceptions: dict[str, Any], stored: Format) -> None:
    """Write results and exceptions, both or none of them. Raises SchemaError and OSError.

    collected: the fields of schema 1 with values as the collectors left them. It is not changed.
    """
    writers = {files.results(stored): _results_writer(collected, stored),
               files.exceptions: javascript_writer(EXCEPTIONS, plain(exceptions))}
    (files.folder / FOLDER).mkdir(parents=True, exist_ok=True)
    replace_files(writers)
