"""JavaScript files of a report: a line with the name of the variable, then JSON. They are read as text and never run."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from piarun.contracts.checks import SchemaError
from piarun.contracts.files import check_size, replace_file
from piarun.contracts.json_text import Limits, dump, parse
from piarun.contracts.schema_1 import Carried, Saved, from_schema_1, to_schema_1
from piarun.model import Results


RESULTS, EXCEPTIONS = 'scoutsuite_results =', 'exceptions ='  # The first line of each kind of file.


def assigned(content: bytes, first_line: str, name: str, limits: Limits) -> Any:
    """What a file gives to its variable. name: of the file, for messages. An editor may have put a byte order mark first."""
    try:
        head, _, body = content.decode('utf-8-sig').partition('\n')
    except UnicodeDecodeError:
        raise SchemaError(name, 'not UTF-8') from None
    if head.split() != first_line.split():
        raise SchemaError(name, f'the first line is not "{first_line}"')
    return parse(body, limits, name)


def javascript_payload(content: bytes, name: str, limits: Limits) -> Any:
    """The object in the bytes of a results file."""
    return assigned(content, RESULTS, name, limits)


def read_javascript(path: Path, limits: Limits = Limits()) -> Saved:
    check_size(path, limits)
    return from_schema_1(javascript_payload(path.read_bytes(), path.name, limits), limits)


def write_javascript(path: Path, results: Results, carried: Carried | None = None) -> None:
    replace_file(path, javascript_writer(RESULTS, to_schema_1(results, carried)))


def javascript_writer(first_line: str, value: Any) -> Callable[[Path], None]:
    """Fills a new file. A value that JSON does not have is an error now, before there is a file."""
    text = f'{first_line}\n{dump(value)}\n'
    return lambda target: _write(target, text)


def _write(target: Path, text: str) -> None:
    target.write_text(text, encoding='ascii', newline='\n')
