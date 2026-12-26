"""Synthetic scans with a chosen engine, as if the command line had --engine, and their results in a comparable form."""
import contextlib
import functools
import json
from unittest.mock import patch

from ScoutSuite import __main__ as main
from tests.default_output import output_of


def chosen(engine):
    """Every scan inside uses this engine. None: nobody chose one."""
    if engine is None:
        return contextlib.nullcontext()
    return patch.object(main, '_run_impl', functools.partial(main._run_impl, engine=engine))


def _in_order(finding):
    """The engines list items in different orders, and one says null where the other says that there are no references."""
    keys = finding.pop('item_keys', None) or [''] * len(finding['items'])
    return {**finding, 'items': sorted(zip(finding['items'], keys, strict=True)), 'references': finding.get('references') or []}


def outcome(scan, folder, engine):
    """(exit code, files, parts of the results). A part of findings has them in one order; times are masked."""
    with chosen(engine):
        code, files, texts = output_of(scan, folder)
    parts = {name: json.loads(text) for name, text in texts.items() if '/' not in name and not name.endswith(('.html', '.js'))}
    for name in parts:
        if name.endswith('.findings'):
            parts[name] = {rule: _in_order(finding) for rule, finding in parts[name].items()}
    return code, files, parts
