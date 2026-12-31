"""docs/pci/PCI-06/rule-list.csv names every AWS rule with a source and a level that has a reason."""
import collections
import csv
from pathlib import Path
import re

import pytest

from tests.contract.test_rule_coverage import INVENTORY, OWN, RETIRED
from tests.rule_comparison.versions import Version


FOLDER = Path(__file__).resolve().parents[1] / 'docs/pci/PCI-06'
LEVEL_OF = {'D': 'danger', 'W': 'warning', 'R': 'review'}
SOURCE = re.compile(r'https://(docs\.aws\.amazon\.com|pages\.nist\.gov)/\S+')


def read():
    with (FOLDER / 'rule-list.csv').open(encoding='utf-8', newline='') as file:
        return list(csv.DictReader(file))


ROWS = read()


def as_text(arguments):
    """As the list writes them. An argument can be a list itself."""
    return ', '.join(as_text(one) if isinstance(one, (list, tuple)) else str(one) for one in arguments)


def levels():
    """{(file, arguments): {ruleset: level}}"""
    found = collections.defaultdict(dict)
    for name, content in Version(None).rulesets().items():
        for file, entries in content['rules'].items() if name != 'filters.json' else ():
            for entry in entries:
                found[file, as_text(entry.get('args') or ())][name.removesuffix('.json')] = entry['level']
    return found


def test_every_rule_is_in_the_list_once():
    """A row can stay after its rule was retired, so that nothing disappears silently."""
    listed = collections.Counter((row['rule_id'], row['arguments'], row['file']) for row in ROWS)
    rules = collections.Counter((rule.id, as_text(rule.arguments), rule.file)
                                for one in Version(None).rules().values() for rule in one.rules)
    retired = {(row['rule_id'], row['arguments'], row['file']) for row in ROWS if row['plan'] == 'retire'}
    assert max(listed.values()) == 1
    assert set(rules) <= set(listed) and set(listed) - set(rules) <= retired


def test_the_plan_is_what_the_owner_approved():
    with INVENTORY.open(encoding='utf-8', newline='') as file:
        inherited = {Path(row['path']).name for row in csv.DictReader(file)
                     if '/aws/rules/findings/' in row['path'] and row['correspondence'] != OWN}
    plans = {row['file']: row['plan'] for row in ROWS}
    assert {file for file, plan in plans.items() if plan != 'keep'} == inherited
    assert {file.removesuffix('.json') for file, plan in plans.items() if plan == 'retire'} == set(RETIRED)
    assert collections.Counter(plans.values()) == {'keep': 195, 'write': 140, 'retire': 7}


def test_levels_are_those_of_the_rulesets():
    known = levels()
    for row in ROWS:
        found = known.get((row['file'], row['arguments']))
        if found is None:
            assert row['plan'] == 'retire', row['rule_id']
            continue
        first = found.get('default') or found.get('detailed') or next(iter(found.values()))
        others = '; '.join(f'{name}: {level}' for name, level in sorted(found.items()) if level != first)
        assert (row['level'], row['other_rulesets']) == (first, others), row['rule_id']


@pytest.mark.parametrize('row', [row for row in ROWS if row['plan'] != 'retire'],
                         ids=lambda row: f'{row["rule_id"]}[{row["arguments"]}]')
def test_a_rule_has_a_requirement_a_source_and_a_reason(row):
    assert row['insecure_when'] and all(map(SOURCE.fullmatch, row['source'].split())) and row['source']
    fitting = LEVEL_OF[row['reason'][0]]
    assert row['proposed_level'] == ('' if row['level'] == fitting else fitting)
    assert bool(row['question']) == bool(row['proposed_level'])


def test_reasons_and_questions_are_explained():
    text = (FOLDER / 'RULE-LIST.md').read_text(encoding='utf-8')
    assert all(f'`{row["reason"]}`' in text for row in ROWS)
    asked = collections.Counter(row['question'] for row in ROWS if row['question'])
    assert all(f'| {name} |' in text for name in asked if name.startswith('L'))
    left = sum(number for name, number in asked.items() if name.startswith('L'))
    assert (f'{left} rows have a level' if left != 1 else '1 row has a level') in text
