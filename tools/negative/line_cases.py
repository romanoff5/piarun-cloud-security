"""Deliberate violations of the record of inherited lines, and approved changes that must pass."""
import json
from pathlib import Path

from tools import pci_git
from tools.negative.case import Case
from tools.pci_provenance import UPSTREAM, source_lines

RECORD, RULES = 'tools/ratchet/inherited_lines.json', 'tools/pci_provenance.py'
RESTORED, OWN = 'ScoutSuite/core/conditions.py', 'ScoutSuite/core/new_file.py'
PRESENT = 'ScoutSuite/providers/aliyun/facade/ecs.py'  # An inherited file that no ticket replaces soon.
THIRD, PHASE = 'THIRD_PARTY = {', "'C14': 'PCI-07'"
APPROVED = {'date': '2026-12-25', 'ticket': 'synthetic', 'approval': 'synthetic', 'reason': 'synthetic'}


def upstream(path):
    return pci_git.git('show', f'{UPSTREAM}:{path}').decode('utf-8').replace('\r\n', '\n')


def _now():
    """The record of this checkout."""
    return json.loads((Path(__file__).parents[2] / RECORD).read_text(encoding='utf-8'))


def _size(text):
    return len(source_lines(text.encode('utf-8')))


def _record(change):
    def edit(text):
        record = json.loads(text)
        change(record)
        return json.dumps(record, indent=1)
    return edit


def _more(phase, number, name=None, **entry):
    """A higher recorded number, with an entry that allows it if a name of a list is given."""
    def change(record):
        record['lines'][phase] = record['lines'].get(phase, 0) + number
        if name:
            record[name].append({**APPROVED, 'lines': {phase: number}, **entry})
    return _record(change)


def _case(kind, name, edits, message, *arguments, passes=False):
    return Case('lines', kind, name, edits, message, arguments, passes=passes)


def _code():
    old = upstream(RESTORED)
    lines = _size(old)  # No inherited line is left for PCI-04.
    yield _case('violation', 'restored file', {RESTORED: old}, f'PCI-04: {lines} inherited lines, allowed 0')
    yield _case('violation', 'copy under a new name', {OWN: upstream('ScoutSuite/core/ruleset.py')}, 'PCI-04: ')
    yield _case('violation', 'copy with another ending', {'ScoutSuite/core/new_file.txt': old}, 'PCI-04: ')
    yield _case('violation', 'inherited code in piarun', {'piarun/engine/copied.py': old}, 'piarun: ')
    yield _case('violation', 'restored file and higher number', {RESTORED: old, RECORD: _more('PCI-04', lines)}, 'allowed 0')
    yield _case('violation', 'rollback larger than its entry', {
        RESTORED: old, RECORD: _more('PCI-04', lines, 'rollbacks', lines={'PCI-04': lines - 1})}, f'allowed {lines - 1}')
    yield _case('violation', 'deleted file, number not lowered', {PRESENT: None}, 'Run "update"')
    yield _case('violation', 'more in one phase, less in another', {PRESENT: None, RESTORED: old}, 'allowed 0')


def _hidden():
    present = upstream(PRESENT)
    yield _case('tampering', 'file hidden by an excluded name', {PRESENT: None, 'ScoutSuite/output/result.key': present},
                'ScoutSuite/output/result.key: not counted, and not named')
    yield _case('tampering', 'file hidden by a binary ending', {PRESENT: None, 'ScoutSuite/output/result.png': present},
                'ScoutSuite/output/result.png: not counted, and not named')
    yield _case('tampering', 'new folder that nobody declared', {PRESENT: None, 'elsewhere/result.py': present},
                'elsewhere/: is it production?')


def _tampered():
    state = _now()
    number, entries = state['lines']['PCI-07'], len(state['adjustments'])
    yield _case('tampering', 'raised number', {RECORD: _more('PCI-07', 5)}, f'recorded {number + 5}')
    yield _case('tampering', 'lowered number', {RECORD: _more('PCI-07', -5)}, f'recorded {number - 5}')
    yield _case('tampering', 'number of the audit changed', {
        RECORD: _record(lambda record: record['audited'].update({'PCI-04': 9999}))}, 'audited commit were changed')
    yield _case('tampering', 'adjustment removed', {RECORD: _record(lambda record: record['adjustments'].clear())},
                'an earlier entry of adjustments was changed or removed')
    yield _case('tampering', 'adjustment without an approval', {
        RECORD: _more('PCI-04', 0, 'adjustments', approval='')}, f'adjustments {entries + 1}: approval is missing')
    yield _case('tampering', 'adjustment that nothing explains', {
        RECORD: _record(lambda record: record['adjustments'].append({**APPROVED, 'lines': {'PCI-04': -5}}))}, 'adjustments name -5')
    yield _case('tampering', 'uncounted file without a reason', {
        RECORD: _record(lambda record: record['not_counted'].update({'ScoutSuite/x.png': ''}))}, 'without a reason')
    yield _case('tampering', 'field removed', {RECORD: _record(lambda record: record.pop('rollbacks'))}, 'other fields')
    yield _case('tampering', 'record deleted', {RECORD: None}, 'FileNotFoundError')
    yield _case('input', 'commit that is not in the checkout', {}, 'is not in this repository', '--base', '1' * 40)
    yield _case('input', 'no commit', {}, 'no commit to compare with', '--base', '')


def _rules():
    """These need a full count, which takes longer."""
    def third(text):
        return text.replace(THIRD, THIRD + f"\n    '{PRESENT}': 'x',", 1)

    def phase(text):
        return text.replace(PHASE, "'C14': 'PCI-08'", 1)
    yield _case('tampering', 'counting rules changed', {RULES: lambda text: text + '\n'}, 'the counting rules changed')
    yield _case('tampering', 'inherited file called third-party text', {RULES: third}, 'the counting rules change the number by -')
    yield _case('tampering', 'phase of a component changed', {RULES: phase}, 'PCI-07: the counting rules change the number by -')


def line_cases():
    yield from _code()
    yield from _hidden()
    yield from _tampered()
    yield from _rules()
    yield _case('violation', 'approved rollback', {
        RESTORED: upstream(RESTORED), RECORD: _more('PCI-04', _size(upstream(RESTORED)), 'rollbacks')}, '0 problems', passes=True)
    yield _case('violation', 'own new code', {OWN: 'NAME = "something that nobody wrote before"\n'}, '0 problems', passes=True)
    yield _case('violation', 'line endings of Windows', {OWN: 'NAME = "x"\r\n'}, '0 problems', passes=True)
