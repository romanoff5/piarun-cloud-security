"""No inherited rule of the default AWS ruleset is without a case."""
import collections
import csv
import importlib
import json
import pkgutil
from pathlib import Path

from tests.contract import cases


ROOT = Path(__file__).resolve().parents[2]
RULES = 'ScoutSuite/providers/aws/rules'
INVENTORY = ROOT / 'docs/pci/PCI-01/PCI-01-PROVENANCE-INVENTORY.csv'
OWN = 'none'  # The inventory found no relation with a file of the original project.


def default_rules():
    """How many rules each inherited file contributes to the default ruleset: one for each set of arguments."""
    with INVENTORY.open(encoding='utf-8', newline='') as file:
        inherited = {row['path'] for row in csv.DictReader(file) if row['correspondence'] != OWN}
    ruleset = json.loads((ROOT / RULES / 'rulesets/default.json').read_text(encoding='utf-8'))
    enabled = {name: sum(1 for entry in entries if entry['enabled']) for name, entries in ruleset['rules'].items()}
    return {name.removesuffix('.json'): count for name, count in enabled.items()
            if count and f'{RULES}/findings/{name}' in inherited}


def all_cases():
    modules = [importlib.import_module(f'{cases.__name__}.{module.name}') for module in pkgutil.iter_modules(cases.__path__)]
    return [case for module in modules for case in module.CASES]


def test_every_rule_has_one_case():
    found = all_cases()
    counts = collections.Counter(case.file for case in found)
    assert counts == default_rules()
    assert len({case.rule for case in found}) == len(found)
    assert (len(counts), len(found)) == (111, 158)


def test_every_disagreement_is_described():
    text = (ROOT / 'docs/pci/PCI-02/DISAGREEMENTS.md').read_text(encoding='utf-8')
    marked = {case.differs for case in all_cases() if case.differs}
    assert marked and all(f'\n| {name} |' in text for name in marked)
