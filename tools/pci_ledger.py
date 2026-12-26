"""Check the provenance ledger of independent PCI components; see docs/pci/PROVENANCE-GOVERNANCE.md."""
import datetime
import fnmatch
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent.parent
LEDGER = 'docs/pci/ledger'
GOVERNED = ('tests/contract/*', 'tests/test_pci02a_*.py', 'tests/collection/*', 'tests/test_collection_*.py', 'piarun/*')
FIELDS = {'component', 'ticket', 'date', 'kind', 'files', 'sources', 'decisions', 'author', 'exposure', 'reviewer', 'limits'}
OPEN_SOURCES = {'provider-documentation', 'sdk-model', 'standard', 'law', 'requirement', 'observed-output', 'local-code'}
KINDS = {'component': OPEN_SOURCES, 'contract-test': OPEN_SOURCES, 'description': OPEN_SOURCES,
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


def _is_date(value):
    try:
        return bool(datetime.date.fromisoformat(value))
    except (TypeError, ValueError):
        return False


def _complete(record, fields):
    return set(record) == fields and all(_filled(value) for value in record.values())


def source_problems(name, entry):
    allowed = KINDS.get(entry['kind'], set())
    problems = [] if entry['sources'] else [f'{name}: sources are required']
    for source in entry['sources']:
        if not _complete(source, {'type', 'reference', 'used_for'}):
            problems.append(f'{name}: incomplete source')
        elif source['type'] not in allowed:
            problems.append(f'{name}: source {source["type"]} is not allowed for {entry["kind"]}')
    return problems


def entry_problems(name, entry, root=ROOT):
    if set(entry) != FIELDS:
        return [f'{name}: fields differ: {sorted(set(entry) ^ FIELDS)}']
    checks = (
        (_filled(entry['component']) and _filled(entry['reviewer']) and _filled(entry['limits']), 'an empty text field'),
        (_is_date(entry['date']), 'date is not a date'),
        ((root / str(entry['ticket'])).is_file(), 'ticket does not exist'),
        (entry['kind'] in KINDS, 'unknown kind'),
        (bool(entry['decisions']), 'decisions are required'),
        (_complete(entry['author'], {'responsible', 'tool', 'input'}), 'incomplete author'),
        (_complete(entry['exposure'], {'level', 'detail'}) and entry['exposure']['level'] in EXPOSURE, 'incomplete exposure'),
    )
    return [f'{name}: {message}' for passed, message in checks if not passed] + source_problems(name, entry)


def ownership_problems(patterns, files):
    problems = []
    for path in files:
        owners = {name for name, pattern in patterns if fnmatch.fnmatchcase(path, pattern)}
        if len(owners) != 1:
            problems.append(f'{path}: belongs to {len(owners)} ledger entries instead of one')
    return problems


def ledger_problems(ledger, files, root=ROOT):
    patterns = [(name, pattern) for name, entry in ledger.items() for pattern in entry.get('files', [])]
    problems = [problem for name, entry in ledger.items() for problem in entry_problems(name, entry, root)]
    unmatched = [f'{name}: no file matches {pattern}' for name, pattern in patterns if not any(root.glob(pattern))]
    return problems + ownership_problems(patterns, files) + unmatched


def main():
    problems = ledger_problems(read_ledger(), governed_files())
    print('\n'.join(problems) or f'Ledger complete: {len(governed_files())} governed files, {len(read_ledger())} entries')
    return bool(problems)


if __name__ == '__main__':
    sys.exit(main())
