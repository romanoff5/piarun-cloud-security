"""Deliberate violations of the import boundaries, the ledger and the architecture ratchet."""
import json

from tools import pci_boundaries, pci_ledger
from tools.negative.case import Case

ENTRY = 'docs/pci/ledger/pci03-model.json'
BASELINE, EXCEPTIONS, METRICS = (f'tools/ratchet/{name}' for name in ('baseline.json', 'exceptions.json', 'metrics.py'))
OLD_FILE = 'ScoutSuite/core/cli_parser.py'
SUFFIXES = ('.py', '.js', '.mjs', '.cjs', '.ts', '.css', '.html', '.ps1', '.psm1', '.sh')


def _import(name, path, text, message):
    return Case('boundaries', 'violation', name, {path: text}, message, alone=False)


def boundary_cases():
    parts = pci_boundaries.PARTS
    for part, allowed in parts.items():
        for other in parts:
            if other != part and other not in allowed:
                yield _import(f'{part} imports {other}', f'piarun/{part}/case_{other}.py',
                              f'def f():\n    from piarun.{other} import y\n', f'piarun.{part} may not import piarun.{other}')
    for top in pci_boundaries.NEVER:
        yield _import(f'piarun imports {top}', f'piarun/model/case_{top}.py', f'import {top}\n', f'may not import {top}')
    for sdk in pci_boundaries.SDKS:
        yield _import(f'SDK {sdk} outside of the providers', f'piarun/model/case_{sdk}.py', f'import {sdk}\n', 'may use an SDK')
    for call in pci_boundaries.DYNAMIC:
        yield _import(f'{call} hides an import', f'piarun/rules/case{call}.py', f'{call}("x")\n', f'{call} hides what is imported')
    yield _import('other form: from ... import', 'piarun/model/form_from.py', 'from ScoutSuite.core import rule\n',
                  'may not import ScoutSuite')
    yield _import('other form: relative import', 'piarun/model/form_dots.py', 'from ..contracts import paths\n',
                  'may not import piarun.contracts')
    yield _import('other form: SDK in the engine', 'piarun/engine/form_sdk.py', 'import boto3\n', 'may use an SDK')
    yield _import('part that no decision knows', 'piarun/helpers.py', 'x = 1\n', 'not a part of piarun')
    yield _import('scanner imports piarun', 'ScoutSuite/core/case_new.py', 'import piarun.model\n', 'may import piarun')


def _changed(change):
    def edit(text):
        entry = json.loads(text)
        change(entry)
        return json.dumps(entry)
    return edit


def ledger_cases():
    def case(name, change, message):
        return Case('ledger', 'violation', name, {ENTRY: _changed(change)}, message)
    yield Case('ledger', 'violation', 'file without an entry', {'piarun/new.py': 'x = 1\n'}, 'belongs to 0 ledger entries')
    yield Case('ledger', 'violation', 'file with two entries', {
        'docs/pci/ledger/second.json': json.dumps({'files': ['piarun/model/*']})}, 'belongs to 2 ledger entries')
    for field in sorted(pci_ledger.FIELDS):
        yield case(f'without {field}', lambda entry, field=field: entry.pop(field), f"fields differ: ['{field}']")
    for name, change, message in (
            ('date is no date', {'date': 'yesterday'}, 'date is not a date'),
            ('ticket does not exist', {'ticket': 'x.md'}, 'ticket does not exist'),
            ('unknown kind', {'kind': 'x'}, 'unknown kind'), ('no decision', {'decisions': []}, 'decisions are required'),
            ('incomplete author', {'author': {}}, 'incomplete author'),
            ('unknown exposure', {'exposure': {'level': 'some', 'detail': 'x'}}, 'incomplete exposure'),
            ('no source', {'sources': []}, 'sources are required'), ('empty limits', {'limits': ' '}, 'an empty text field'),
            ('source without its use', {'sources': [{'type': 'law', 'reference': 'x'}]}, 'incomplete source'),
            ('inherited source of a component', {'sources': [{'type': 'inherited-source', 'reference': 'x', 'used_for': 'x'}]},
             'source inherited-source is not allowed for component'),
            ('pattern without a file', {'files': ['piarun/none.py']}, 'no file matches piarun/none.py')):
        yield case(name, lambda entry, change=change: entry.update(change), message)


def _raised(text):
    baseline = json.loads(text)
    baseline['violations'][OLD_FILE]['']['file_lines'] += 5
    return json.dumps(baseline, indent=1)


def _other_limit(text):
    baseline = json.loads(text)
    baseline['limits']['file_lines'] += 5
    return json.dumps(baseline, indent=1)


def _size_cases():
    deep = ''.join('    ' * level + 'if a:\n' for level in range(1, 6)) + '    ' * 6 + 'a = 1\n'
    for suffix in SUFFIXES:
        text = 'x = 1\n' if suffix == '.py' else 'x\n'
        yield f'file of 201 lines, {suffix}', f'piarun/model/big{suffix}', text * 201, 'file_lines: 201'
    for name, text, message in (
            ('function of 51 lines', 'def f():\n' + '    a = 1\n' * 50, 'function_lines: 51'),
            ('class of 151 lines', 'class A:\n' + '    a = 1\n' * 150, 'class_lines: 151'),
            ('cyclomatic complexity 11', 'def f(a):\n' + '    if a:\n        a = 1\n' * 10, 'cyclomatic: 11'),
            ('cognitive complexity 18', 'def f(a):\n' + '    for b in a:\n        if b:\n            a = 1\n' * 6, 'cognitive: 18'),
            ('nesting depth 5', 'def f(a):\n' + deep, 'nesting: 5'),
            ('six parameters', 'def f(a, b, c, d, e, g):\n    pass\n', 'parameters: 6')):
        yield name, f'piarun/model/{message.split(":")[0]}.py', text, message


def ratchet_cases():
    for name, path, text, message in _size_cases():
        yield Case('ratchet', 'violation', name, {path: text}, message, alone=False)
    yield Case('ratchet', 'violation', 'old file got longer', {OLD_FILE: lambda text: text + '\n\nX = 1\n'}, 'file_lines',
               alone=False)
    yield Case('ratchet', 'tampering', 'raised baseline', {BASELINE: _raised}, 'the baseline was raised')
    yield Case('ratchet', 'tampering', 'other limit in the baseline', {BASELINE: _other_limit}, 'made for other limits')
    yield Case('ratchet', 'tampering', 'limit raised in the code and in the baseline', {
        BASELINE: _other_limit, METRICS: lambda text: text.replace("'file_lines': 200", "'file_lines': 205")}, 'made for other limits')
    good = {'path': 'a.py', 'symbol': '', 'metric': 'file_lines', 'value': 300, 'reason': 'r', 'alternatives': 'n',
            'approval': 'o', 'ticket': '.scratch/pci-03/spec.md', 'expires': '2099-01-01'}
    for name, entry, message in (('expired exception', {**good, 'expires': '2020-01-01'}, 'expired'),
                                 ('exception that nothing needs', good, 'a.py'), ('incomplete exception', {'path': 'a.py'}, 'a.py')):
        yield Case('ratchet', 'tampering', name, {EXCEPTIONS: json.dumps([entry])}, message)
