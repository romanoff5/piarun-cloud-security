"""The data files of one report: their names, their content, and writing them together."""
from __future__ import annotations

from collections.abc import Callable
import dataclasses
import enum
from pathlib import Path
from typing import Any

from piarun.contracts.checks import SchemaError, typed
from piarun.contracts.files import Write, read_content, replace_files
from piarun.contracts.javascript import EXCEPTIONS, RESULTS, javascript_writer, text_writer
from piarun.contracts.json_text import Limits, dump, parse
from piarun.contracts.payload import results_payload
from piarun.contracts.plain import plain
from piarun.contracts.sqlite import sqlite_writer


FOLDER = 'scoutsuite-results'
READABLE = 4  # Spaces for each level in a file that people read.


class Format(enum.Enum):
    """How the results are stored. The value is the ending of the file."""

    JAVASCRIPT = 'js'
    SQLITE = 'db'


@dataclasses.dataclass(frozen=True, slots=True)
class ScanFiles:
    """Where the files of the report with this name are. folder: the one with the page of the report."""

    folder: Path
    name: str
    stored: Format = Format.JAVASCRIPT

    @property
    def page(self) -> Path:
        return self.folder / f'{self.name}.html'

    @property
    def results(self) -> Path:
        return self.folder / FOLDER / f'scoutsuite_results_{self.name}.{self.stored.value}'

    @property
    def exceptions(self) -> Path:
        return self.folder / FOLDER / f'scoutsuite_exceptions_{self.name}.js'

    @property
    def errors(self) -> Path:
        return self.folder / FOLDER / f'scoutsuite_errors_{self.name}.json'


@dataclasses.dataclass(frozen=True, slots=True)
class Content:
    """What a scan leaves, with values as the collectors made them.

    collected: the fields of schema 1. exceptions: {service: {rule: [item path]}}. errors: those behind these results, or None
    if nobody knows whether the file of an earlier scan still has some.
    """

    collected: dict[str, Any]
    exceptions: dict[str, Any]
    errors: list[Any] | None = dataclasses.field(default_factory=list)


def _writers(files: ScanFiles, content: Content, indent: int | None) -> dict[Path, Write]:
    payload = results_payload(content.collected)
    stored = sqlite_writer(payload) if files.stored is Format.SQLITE else javascript_writer(RESULTS, payload, indent)
    writers = {files.results: stored, files.exceptions: javascript_writer(EXCEPTIONS, plain(content.exceptions), indent)}
    # Without errors there is no file. One of an earlier scan becomes an empty list, so that it says nothing wrong.
    if content.errors or content.errors is not None and files.errors.exists():
        # An error can hold an object of an SDK. It is for people, and the results have the gap.
        writers[files.errors] = text_writer(dump(plain(content.errors, []), indent=READABLE) + '\n')
    return writers


def read_errors(path: Path, limits: Limits = Limits()) -> list[dict[str, Any]]:
    """The errors of an earlier scan, none without a file. Raises SchemaError and OSError."""
    if not path.exists():
        return []
    try:
        text = read_content(path, limits).decode('utf-8')
    except UnicodeDecodeError:
        raise SchemaError(path.name, 'not UTF-8') from None
    errors = typed(parse(text, limits, path.name), list, path.name)
    return [typed(error, dict, path.name) for error in errors]


def write_scan(files: ScanFiles, content: Content, indent: int | None = None,
               wanted: Callable[[Path], bool] = lambda path: True) -> None:
    """Write results, exceptions and, if there are any, errors: all or none of them. Raises SchemaError and OSError.

    wanted: is asked for each file, in this order, after everything is known to be writable. The others stay as they are.
    """
    writers = {path: write for path, write in _writers(files, content, indent).items() if wanted(path)}
    (files.folder / FOLDER).mkdir(parents=True, exist_ok=True)
    replace_files(writers)
