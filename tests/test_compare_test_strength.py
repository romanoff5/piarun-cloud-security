"""tools/compare_test_strength.py finds a fault that only the old tests notice, and leaves no fault behind."""
import ast
import importlib
import sys

import pytest

from tools import compare_test_strength as tool


MODULE = '''
def is_open(port, first, last):
    return first <= port and port <= last
'''
STRONG = '''
from sample_ports import is_open
def test_inside(): assert is_open(5, 1, 9)
def test_edges(): assert is_open(1, 1, 9) and is_open(9, 1, 9)
def test_outside(): assert is_open(0, 1, 9) is False and is_open(10, 1, 9) is False
'''
WEAK = '''
from sample_ports import is_open
def test_inside(): assert is_open(5, 1, 9)
def test_outside(): assert not is_open(10, 1, 9)
'''


@pytest.fixture
def sample(tmp_path, monkeypatch):
    for name, text in (('sample_ports', MODULE), ('test_strong', STRONG), ('test_weak', WEAK)):
        (tmp_path / f'{name}.py').write_text(text, encoding='utf-8')
        monkeypatch.delitem(sys.modules, name, raising=False)
    # Or the second pytest starts at a folder far above and walks through the shared Temp, where other tests delete theirs.
    (tmp_path / 'pytest.ini').touch()
    monkeypatch.syspath_prepend(tmp_path)
    return tmp_path


def run(folder, old, new):
    return tool.main(['sample_ports', '--old', str(folder / old), '--new', str(folder / new)])


def test_a_weaker_replacement_loses_faults(sample, capsys):
    assert run(sample, 'test_strong.py', 'test_weak.py') == 1
    text = capsys.readouterr().out
    assert text.startswith('4 faults. Noticed by the old tests: 4, by the new tests: 2, by neither: 0')
    assert text.count('LOST') == 2 and 'LtE -> Lt, noticed by ' in text


def test_a_stronger_replacement_loses_nothing(sample, capsys):
    assert run(sample, 'test_weak.py', 'test_strong.py') == 0
    assert 'LOST' not in capsys.readouterr().out


def test_no_fault_stays_behind(sample):
    module = importlib.import_module('sample_ports')
    _, tree = next(tool.faults(MODULE))
    with tool._with_fault(module, tree):
        assert module.is_open(5, 1, 9) is None
    assert module.is_open(5, 1, 9) is True


def test_tests_that_fail_anyway_are_refused(sample):
    (sample / 'test_weak.py').write_text('def test_wrong(): assert False', encoding='utf-8')
    with pytest.raises(RuntimeError, match='did not run'):
        run(sample, 'test_strong.py', 'test_weak.py')


@pytest.mark.parametrize('line, change', [
    ('a == b', 'Eq -> NotEq'), ('a and b', 'And -> Or'), ('not a', 'not removed'), ('f(True)', 'True -> False'),
    ('f(3)', '3 -> 4'), ('a not in b', 'NotIn -> In')])
def test_every_kind_of_fault_is_one_change(line, change):
    (what, tree), = tool.faults(f'def one(a, b, f):\n    x = {line}\n')
    assert what.partition(' ')[2].partition(' ')[2] == change
    assert ast.unparse(tree) != ast.unparse(ast.parse(f'def one(a, b, f):\n    x = {line}\n'))
