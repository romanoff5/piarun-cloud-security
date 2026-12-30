"""No inherited rule of the default AWS ruleset is without a case."""
import collections
import csv
import importlib
import json
import pkgutil
from pathlib import Path

from tests.contract import cases, optional_cases


ROOT = Path(__file__).resolve().parents[2]
RULES = 'ScoutSuite/providers/aws/rules'
INVENTORY = ROOT / 'docs/pci/PCI-01/PCI-01-PROVENANCE-INVENTORY.csv'
OWN = 'none'  # The inventory found no relation with a file of the original project.
# Files that PCI-06 removes instead of writing them anew, with the number of their rules (.scratch/pci-06/spec.md, decision A).
RETIRED = dict.fromkeys((
    'ec2-instance-in-security-group', 'ec2-security-group-whitelists-aws-ip-from-banned-region', 'iam-human-user-with-policies',
    'iam-service-user-with-password', 'iam-user-not-in-category-group', 'iam-user-not-in-common-group',
    'rds-postgres-instance-with-invalid-certificate'), 1)
# The part of them that is done.
REMOVED = {'ec2-instance-in-security-group', 'ec2-security-group-whitelists-aws-ip-from-banned-region',
           'rds-postgres-instance-with-invalid-certificate'}


def rules_of_inherited_files(enabled=True):
    """How many rules each inherited file has in the default ruleset, enabled or not: one for each set of arguments."""
    with INVENTORY.open(encoding='utf-8', newline='') as file:
        inherited = {row['path'] for row in csv.DictReader(file) if row['correspondence'] != OWN}
    ruleset = json.loads((ROOT / RULES / 'rulesets/default.json').read_text(encoding='utf-8'))
    counts = {name: sum(1 for entry in entries if entry['enabled'] is enabled) for name, entries in ruleset['rules'].items()}
    return {name.removesuffix('.json'): count for name, count in counts.items()
            if count and f'{RULES}/findings/{name}' in inherited}


def all_cases(package=cases):
    modules = [importlib.import_module(f'{package.__name__}.{module.name}') for module in pkgutil.iter_modules(package.__path__)]
    return [case for module in modules for case in module.CASES]


def test_every_rule_has_one_case():
    found = all_cases()
    counts = collections.Counter(case.file for case in found)
    assert counts == rules_of_inherited_files()
    assert len({case.rule for case in found}) == len(found)
    assert (len(counts), len(found)) == (111, 158)


def test_every_rule_that_is_not_enabled_has_a_case_or_goes():
    found = all_cases(optional_cases)
    counts = collections.Counter(case.file for case in found)
    left = {name: number for name, number in RETIRED.items() if name not in REMOVED}
    assert {**counts, **left} == rules_of_inherited_files(enabled=False)
    assert not [name for name in REMOVED if (ROOT / RULES / 'findings' / f'{name}.json').exists()]
    assert (len(counts), len(found), len(RETIRED)) == (29, 32, 7)


def test_every_disagreement_is_described():
    text = (ROOT / 'docs/pci/PCI-02/DISAGREEMENTS.md').read_text(encoding='utf-8')
    marked = {case.differs for case in all_cases() + all_cases(optional_cases) if case.differs}
    assert all(f'\n| {name} |' in text for name in marked)
