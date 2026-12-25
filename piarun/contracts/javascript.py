"""Results in a JavaScript file: a line with the name of the variable, then JSON. The file is read as text and never run."""
from __future__ import annotations

from pathlib import Path

from piarun.contracts.checks import SchemaError
from piarun.contracts.files import check_size, replace_file
from piarun.contracts.json_text import Limits, dump, parse
from piarun.contracts.schema_1 import Carried, Saved, from_schema_1, to_schema_1
from piarun.model import Results


FIRST_LINE = 'scoutsuite_results ='


def read_javascript(path: Path, limits: Limits = Limits()) -> Saved:
    check_size(path, limits)
    try:
        head, _, body = path.read_bytes().decode('utf-8').partition('\n')
    except UnicodeDecodeError:
        raise SchemaError(path.name, 'not UTF-8') from None
    if head.strip() != FIRST_LINE:
        raise SchemaError(path.name, 'the first line is not that of a results file')
    return from_schema_1(parse(body, limits, path.name), limits)


def write_javascript(path: Path, results: Results, carried: Carried | None = None) -> None:
    text = f'{FIRST_LINE}\n{dump(to_schema_1(results, carried))}\n'
    replace_file(path, lambda target: _write(target, text))


def _write(target: Path, text: str) -> None:
    target.write_text(text, encoding='ascii', newline='\n')
