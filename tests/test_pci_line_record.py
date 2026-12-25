"""Which changes of the recorded numbers of inherited lines are allowed. Reads no Git objects."""
import json
from pathlib import Path

import pytest

from tools.pci_inherited_lines import RECORD
from tools.ratchet import inherited, line_record

APPROVED = {'date': 'd', 'ticket': 't', 'approval': 'a', 'reason': 'r'}


def record(lines=10, **changes):
    return {'audited': {'PCI-04': 12}, 'adjustments': [], 'rollbacks': [], 'rules': 'one', 'not_counted': {},
            'lines': {'PCI-04': lines}, **changes}


def judged(new, counted, former=10, before=None, rules='one', **changes):
    state = line_record.State(new, before or record(), {'PCI-04': counted}, {'PCI-04': former}, rules, set(), set())
    return line_record.problems(state._replace(**changes))


@pytest.mark.parametrize('recorded, counted, messages', [
    (10, 10, []), (9, 9, []),
    (10, 11, ['PCI-04: 11 inherited lines, allowed 10', 'PCI-04: 11 inherited lines, recorded 10']),
    (10, 9, ['PCI-04: 9 inherited lines, recorded 10. Run "update"']),
    (11, 11, ['PCI-04: 11 inherited lines, allowed 10']), (11, 10, ['PCI-04: 10 inherited lines, recorded 11. Run "update"'])])
def test_higher_fails_and_lower_must_be_recorded(recorded, counted, messages):
    assert judged(record(recorded), counted) == messages


def test_an_approved_rollback_allows_exactly_its_lines():
    entry = {**APPROVED, 'lines': {'PCI-04': 2}}
    assert judged(record(12, rollbacks=[entry]), 12) == []
    assert judged(record(13, rollbacks=[entry]), 13) == ['PCI-04: 13 inherited lines, allowed 12']
    # In the next commit the entry is history and allows nothing more.
    assert judged(record(14, rollbacks=[entry]), 14, former=12, before=record(12, rollbacks=[entry])) == [
        'PCI-04: 14 inherited lines, allowed 12']


def test_other_rules_must_name_what_they_change():
    named = record(7, rules='two', adjustments=[{**APPROVED, 'lines': {'PCI-04': -3}}])
    assert judged(named, 7, former=7, rules='two') == []
    assert judged(record(7, rules='two'), 7, former=7, rules='two') == [
        'PCI-04: the counting rules change the number by -3, adjustments name +0']
    assert judged(record(), 10, rules='two') == ['the counting rules changed. Run "update"']


def test_an_adjustment_cannot_hide_a_change_of_the_code():
    hidden = record(7, adjustments=[{**APPROVED, 'lines': {'PCI-04': -3}}])
    assert judged(hidden, 7) == ['PCI-04: the counting rules change the number by +0, adjustments name -3']


@pytest.mark.parametrize('change, message', [
    ({'audited': {'PCI-04': 99}}, 'the numbers of the audited commit were changed'),
    ({'adjustments': []}, 'an earlier entry of adjustments was changed or removed'),
    ({'adjustments': [{**APPROVED, 'reason': '', 'lines': {'PCI-04': -1}}]}, 'adjustments 1: reason is missing'),
    ({'not_counted': {'a.png': ''}}, 'a.png: not counted, without a reason'),
    ({'more': 1}, "the record has other fields: ['more']")])
def test_the_history_of_the_record_stays(change, message):
    before = record(adjustments=[{**APPROVED, 'lines': {'PCI-04': -1}}])
    assert judged({**before, **change}, 10, before=before) == [message]


def test_uncounted_files_are_named_and_exist():
    named = record(not_counted={'ScoutSuite/old.png': 'An image'})
    assert judged(named, 10, not_counted={'ScoutSuite/a.key'}, unsorted={'elsewhere'}) == [
        'ScoutSuite/a.key: not counted, and not named in the record',
        'ScoutSuite/old.png: named as not counted, but it is counted or gone',
        'elsewhere/: is it production? tools/ratchet/inherited.py must say so']


def test_the_record_keeps_the_published_number_of_the_audit():
    root = Path(__file__).resolve().parents[1]
    numbers = json.loads((root / RECORD).read_text(encoding='utf-8'))
    assert sum(numbers['audited'].values()) == 58107
    assert '58,107' in (root / 'docs/pci/PCI-01/PCI-01-ROADMAP.md').read_text(encoding='utf-8')
    assert numbers['rules'] == inherited.rules_digest(root)
    assert line_record.form_problems(numbers) == []
