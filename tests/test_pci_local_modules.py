"""The review of the local modules is complete: one result with a reason for each module of the list."""
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LIST = 'local_modules_without_inherited_imports_list'
RESULTS = {'**keep**', '**keep after changes**', '**write anew**', '**retire**'}


def _find(tree, name):
    if not isinstance(tree, dict):
        return None
    return tree.get(name) or next((found for found in (_find(value, name) for value in tree.values()) if found), None)


def _rows():
    text = (ROOT / 'docs/pci/PCI-03/LOCAL-MODULES.md').read_text(encoding='utf-8')
    table = text.split('<!-- table -->\n')[1].split('<!-- end of table -->')[0]
    return [[cell.strip() for cell in line.strip('|').split('|')] for line in table.splitlines()[2:]]


def test_each_module_of_the_list_has_one_result_with_a_reason():
    metrics = json.loads((ROOT / 'docs/pci/PCI-01/PCI-01-METRICS.json').read_text(encoding='utf-8'))
    rows = _rows()
    assert sorted(row[0].strip('`') for row in rows) == sorted(_find(metrics, LIST))
    for module, *_, result, part, phase, reason in rows:
        assert result in RESULTS, module
        assert phase.startswith('PCI-') and len(reason) > 20, module
        assert (part == '-') == (result == '**retire**'), module
