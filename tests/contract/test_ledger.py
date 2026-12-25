"""The provenance ledger covers every governed file, and its check finds gaps."""
import copy

import pytest

from tools.pci_ledger import governed_files, ledger_problems, read_ledger


def test_every_governed_file_has_exactly_one_complete_entry():
    assert governed_files()
    assert ledger_problems(read_ledger(), governed_files()) == []


def test_a_file_without_an_entry_is_found():
    assert ledger_problems(read_ledger(), ['tests/contract/not_recorded.py']) == [
        'tests/contract/not_recorded.py: belongs to 0 ledger entries instead of one']


@pytest.mark.parametrize('change, expected', [
    (lambda entry: entry.pop('exposure'), 'fields differ'),
    (lambda entry: entry.update(sources=[]), 'sources are required'),
    (lambda entry: entry.update(date='soon'), 'date is not a date'),
    (lambda entry: entry.update(files=['tests/contract/none_*.py']), 'no file matches'),
    (lambda entry: entry['exposure'].update(level='unknown'), 'incomplete exposure'),
    (lambda entry: entry['sources'].append(
        {'type': 'inherited-source', 'reference': 'any', 'used_for': 'expected result'}), 'is not allowed for contract-test'),
])
def test_an_incomplete_or_forbidden_entry_is_found(change, expected):
    entry = copy.deepcopy(read_ledger()['pci02-governance.json'])
    change(entry)
    assert any(expected in problem for problem in ledger_problems({'x.json': entry}, []))


def test_product_code_cannot_name_an_inherited_source():
    entry = {**copy.deepcopy(read_ledger()['pci02-governance.json']), 'kind': 'component'}
    assert ledger_problems({'x.json': entry}, []) == []
    entry['sources'].append({'type': 'inherited-source', 'reference': 'any', 'used_for': 'behaviour'})
    assert any('is not allowed for component' in problem for problem in ledger_problems({'x.json': entry}, []))
