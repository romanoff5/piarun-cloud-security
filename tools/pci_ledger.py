"""Check the provenance ledger of independent PCI components; see docs/pci/PROVENANCE-GOVERNANCE.md."""
import datetime
import fnmatch
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent.parent
LEDGER = 'docs/pci/ledger'
GOVERNED = ('tests/contract/*', 'tests/test_pci02a_*.py', 'piarun/*')
FIELDS = {'component', 'ticket', 'date', 'kind', 'files', 'sources', 'decisions', 'author', 'exposure', 'reviewer', 'limits'}
OPEN_SOURCES = {'provider-documentation', 'sdk-model', 'standard', 'law', 'requirement', 'observed-output', 'local-code'}
KINDS = {'contract-test': OPEN_SOURCES, 'description': OPEN_SOURCES,
         **{kind: OPEN_SOURCES | {'inherited-source'} for kind in ('adapter', 'regression-test', 'tool')}}
EXPOSURE = {'none', 'observed-output', 'inherited-source'}


def governed_files(root=ROOT):
    paths = [path.relative_to(root).as_posix() for top in ('tests', 'piarun') if (root / top).is_dir()
             for path in (root / top).rglob('*') if path.is_file() and '__pycache__' not in path.parts]
    return sorted(path for path in paths if any(fnmatch.fnmatchcase(path, pattern) for pattern in GOVERNED))


def read_ledger(root=ROOT):
    return {path.name: json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / LEDGER).glob('*.json'))}


def _filled(value):
    return isinstance(value, str) and bool(value.strip())


def entry_problems(name, entry, root=ROOT):
    if set(entry) != FIELDS:
        return [f'{name}: fields differ: {sorted(set(entry) ^ FIELDS)}']
    problems = [f'{name}: {field} is empty' for field in ('component', 'reviewer', 'limits') if not _filled(entry[field])]
    try:
        datetime.date.fromisoformat(entry['date'])
    except (TypeError, ValueError):
        problems.append(f'{name}: date is not a date')
    if not (root / str(entry['ticket'])).is_file():
        problems.append(f'{name}: ticket does not exist')
    if entry['kind'] not in KINDS:
        return problems + [f'{name}: unknown kind {entry["kind"]}']
    if not entry['sources'] or not entry['decisions']:
        problems.append(f'{name}: sources and decisions are required')
    for source in entry['sources']:
        if set(source) != {'type', 'reference', 'used_for'} or not all(_filled(value) for value in source.values()):
            problems.append(f'{name}: incomplete source')
        elif source['type'] not in KINDS[entry['kind']]:
            problems.append(f'{name}: source {source["type"]} is not allowed for {entry["kind"]}')
    if set(entry['author']) != {'responsible', 'tool', 'input'} or not all(_filled(value) for value in entry['author'].values()):
        problems.append(f'{name}: incomplete author')
    if (set(entry['exposure']) != {'level', 'detail'} or entry['exposure']['level'] not in EXPOSURE
            or not _filled(entry['exposure']['detail'])):
        problems.append(f'{name}: incomplete exposure')
    return problems


def ledger_problems(ledger, files, root=ROOT):
    problems = [problem for name, entry in ledger.items() for problem in entry_problems(name, entry, root)]
    patterns = [(name, pattern) for name, entry in ledger.items() for pattern in entry.get('files', [])]
    for path in files:
        owners = {name for name, pattern in patterns if fnmatch.fnmatchcase(path, pattern)}
        if len(owners) != 1:
            problems.append(f'{path}: belongs to {len(owners)} ledger entries instead of one')
    for name, pattern in patterns:
        if not any(root.glob(pattern)):
            problems.append(f'{name}: no file matches {pattern}')
    return problems


def main():
    problems = ledger_problems(read_ledger(), governed_files())
    print('\n'.join(problems) or f'Ledger complete: {len(governed_files())} governed files, {len(read_ledger())} entries')
    return bool(problems)


if __name__ == '__main__':
    sys.exit(main())
