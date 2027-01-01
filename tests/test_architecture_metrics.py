"""The metrics of the architecture ratchet: each one exactly at its limit and one above, and how symbols are named."""
import ast
from pathlib import Path
import textwrap

import mccabe
import pytest

from tools.ratchet import metrics


ROOT = Path(__file__).resolve().parents[1]


def function(*lines, head='def f(a, b):'):
    return '\n'.join([head, *('    ' + line for line in lines)]) + '\n'


def nested(depth):
    return function(*['    ' * level + 'if a:' for level in range(depth)], '    ' * depth + 'return b')


# metric: a source whose value is the given number
SOURCES = {
    'file_lines': lambda value: 'x = 1\n' * (value - 1) + 'x = 2',  # The last line has no line break.
    'function_lines': lambda value: function(*['a = b'] * (value - 1)),
    'class_lines': lambda value: 'class C:\n' + '    x = 1\n' * (value - 1),
    'cyclomatic': lambda value: function(*['if a: b = 1'] * (value - 1)),
    'cognitive': lambda value: function(*['if a: b = 1'] * value),
    'nesting': nested,
    'parameters': lambda value: f'def f(self, {", ".join(f"p{n}" for n in range(value))}, *rest, **more): pass'}


@pytest.mark.parametrize('metric', metrics.LIMITS)
def test_the_limit_itself_is_allowed_and_one_more_is_not(metric):
    limit = metrics.LIMITS[metric]
    symbol = {'file_lines': metrics.FILE, 'class_lines': 'C'}.get(metric, 'f')
    assert metrics.measure('a.py', SOURCES[metric](limit))[symbol][metric] == limit
    assert metric not in metrics.violations('a.py', SOURCES[metric](limit)).get(symbol, {})
    assert metrics.violations('a.py', SOURCES[metric](limit + 1))[symbol][metric] == limit + 1


@pytest.mark.parametrize('cost, lines', [
    (1, ['if a:', '    pass']), (2, ['if a:', '    pass', 'else:', '    pass']),
    (3, ['if a:', '    pass', 'elif b:', '    pass', 'else:', '    pass']),
    (3, ['for x in a:', '    if x:', '        pass']), (4, ['if a and b or a:', '    pass', 'return a or b']),
    (3, ['while a:', '    b = 1 if a else 2']), (1, ['try:', '    pass', 'except ValueError:', '    pass']),
    (3, ['match a:', '    case 1:', '        if b:', '            pass']), (2, ['def inner():', '    if a:', '        pass']),
    (0, ['with a:', '    b = [x for x in a]'])])
def test_cognitive_complexity(cost, lines):
    assert metrics.measure('a.py', function(*lines))['f']['cognitive'] == cost


def test_nesting_ignores_elif_and_starts_again_in_an_inner_function():
    source = function('if a:', '    pass', 'elif b:', '    with a:', '        pass',
                      'def inner():', '    for x in a:', '        pass')
    found = metrics.measure('a.py', source)
    assert (found['f']['nesting'], found['f.inner']['nesting']) == (2, 1)


def test_symbols_have_their_qualified_name_and_a_number_if_it_is_not_unique():
    source = textwrap.dedent('''
        class A:
            @property
            def x(self): return 1
            @x.setter
            def x(self, value): pass
            class B:
                async def y(self): pass
        if True:
            def z(): pass
    ''')
    assert list(metrics.measure('a.py', source)) == ['', 'A', 'A.x', 'A.x#2', 'A.B', 'A.B.y', 'z']


def test_decorators_do_not_count_as_lines_of_a_function():
    assert metrics.measure('a.py', '@d(\n  1,\n  2)\n' + function('pass'))['f']['function_lines'] == 2


@pytest.mark.parametrize('text, lines', [('', 0), ('a', 1), ('a\n', 1), ('a\n\n', 2), ('a\n# b', 2), ('a\x0cb\n', 1)])
def test_physical_lines(text, lines):
    assert metrics.measure('a.css', text) == {'': {'file_lines': lines}}


def test_unreadable_code_is_an_error_that_names_the_file():
    with pytest.raises(SyntaxError) as caught:
        metrics.measure('broken.py', 'def f(:\n')
    assert caught.value.filename == 'broken.py'


def test_moved_code_is_recognized_without_its_name_and_indentation():
    first = metrics.contents('a.py', function('if a:', '    return b'))['f']
    renamed = function('if a:', '', '    return b', head='def g(a, b):')
    moved = metrics.contents('b.py', 'class C:\n' + textwrap.indent(renamed, '    '))
    assert moved['C.g'] == first
    assert metrics.contents('a.py', function('if a:', '    return a'))['f'] != first


def test_cyclomatic_complexity_is_the_one_of_mccabe():
    compared = 0
    for path in sorted((ROOT / 'ScoutSuite/core').rglob('*.py')):
        text = path.read_text(encoding='utf-8')
        visitor = mccabe.PathGraphingAstVisitor()
        visitor.preorder(ast.parse(text), visitor)
        found = metrics.measure(path.name, text)
        for name, graph in visitor.graphs.items():
            if name in found and name + '#2' not in found:  # mccabe also lists loops outside of functions.
                assert found[name]['cyclomatic'] == graph.complexity(), (path.name, name)
                compared += 1
    assert compared > 200
