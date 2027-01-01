"""The metrics of JavaScript functions, and how a language gets into the ratchet. docs/architecture-ratchet.md defines them."""
import json

import pytest

from tests.test_architecture_ratchet import ratchet
from tools.architecture_ratchet import BASELINE
from tools.ratchet import allowances, metrics


def measured(code, path='a.js'):
    return {name: values for name, values in metrics.measure(path, code).items() if name}


def value(metric, body):
    """The metric of a function with this body, or with these parameters."""
    code = f'function f({body}) {{}}' if metric == 'parameters' else f'function f(a, b, c) {{ {body} }}'
    return measured(code)['f'][metric]


@pytest.mark.parametrize('metric, body, expected', [
    ('cyclomatic', '', 1), ('cyclomatic', 'if (a) {} else {}', 2), ('cyclomatic', 'if (a) {} else if (b) {}', 3),
    ('cyclomatic', 'for (;;) {} for (const x of a) {} for (const x in a) {} while (a) {} do {} while (a)', 6),
    ('cyclomatic', 'try { a() } catch { b() } finally {}', 2), ('cyclomatic', 'switch (a) { case 1: case 2: b(); default: c() }', 3),
    ('cyclomatic', 'return a && b || c ? a : b', 1), ('cyclomatic', 'a.map(x => { if (x) {} })', 1),
    ('cognitive', '', 0), ('cognitive', 'for (;;) { if (a) {} }', 3), ('cognitive', 'if (a) {} else if (b) {} else {}', 3),
    ('cognitive', 'return a && b && c', 1), ('cognitive', 'return a && b || c', 2), ('cognitive', 'return a ?? b', 1),
    ('cognitive', 'return a + b', 0), ('cognitive', 'if (a) { return b ? c : a }', 3), ('cognitive', 'a.map(x => { if (x) {} })', 2),
    ('cognitive', 'try {} catch { while (a) {} }', 3), ('cognitive', 'switch (a) { case 1: if (b) {} }', 3),
    ('nesting', '', 0), ('nesting', 'for (;;) { if (a) {} }', 2), ('nesting', 'if (a) {} else if (b) {} else if (c) {}', 1),
    ('nesting', 'if (a) {} else { if (b) {} }', 2), ('nesting', 'try { switch (a) { case 1: while (b) {} } } catch {}', 3),
    ('nesting', 'if (a) { a.map(() => { if (b) {} }) }', 1),
    ('parameters', '', 0), ('parameters', 'a, b = 1, {c, d}, [e], ...rest', 4), ('parameters', 'a, /* why */ b', 2)])
def test_each_metric(metric, body, expected):
    assert value(metric, body) == expected


def test_lines_and_the_arrow_with_one_name():
    found = measured('const f = x => {\n  return x\n}\nclass A {\n  g() {\n  }\n}\n')
    assert found['f'] == {'function_lines': 3, 'cyclomatic': 1, 'cognitive': 0, 'nesting': 0, 'parameters': 1}
    assert found['A'] == {'class_lines': 4} and found['A.g']['function_lines'] == 2


def test_every_function_has_a_name_that_says_where_it_is():
    code = '''function f() { function g() {} }
        a.b = function () {}; const o = {p: () => 1, q() {}}; $('#x').on('click', () => {}); run(() => {}); run(() => {})
        class A { static h = () => 1; get i() {} set i(x) {} async *j() {} }
        (function () {})(); export default () => 1'''
    assert set(measured(code)) == {'f', 'f.g', 'a.b', 'p', 'q', 'on()', 'run()', 'run()#2', 'A', 'A.h', 'A.i', 'A.i#2', 'A.j',
                                   'anonymous', 'anonymous#2'}


@pytest.mark.parametrize('path', ['a.js', 'a.mjs', 'a.cjs'])
def test_a_file_that_cannot_be_read_is_an_error_and_not_clean(path):
    with pytest.raises(SyntaxError, match=f'{path}.*line 2'):
        metrics.measure(path, 'let a = 1\nfunction f( {')


def test_other_languages_have_a_length_only():
    assert metrics.measure('a.ts', 'function f(a: string) {}\n') == {'': {'file_lines': 1}} == metrics.measure('a.html', '<p>\n')


def test_the_text_of_a_function_is_the_same_under_another_name_and_indent():
    one, two = (metrics.contents('a.js', code) for code in (
        'function first(a) {\n  return a\n}', 'const o = {\n    second: 1,\n    third(a) {}\n}\nfunction other(a) {\n    return a\n}'))
    assert one['first'] == two['other'] != two['third']


def long(lines, name='f'):
    return f'function {name}() {{\n' + '  a()\n' * (lines - 2) + '}\n'


def python_only():
    """A baseline from before JavaScript was measured."""
    data = json.loads(allowances.to_json({}))
    del data['measured']
    return json.dumps(data)


def introduced(root, before, now):
    """(problems before the update, problems after it) if the commit that brings the language also changes the code."""
    found = ratchet(root, {'a.js': now, BASELINE: python_only()}, commits={
        name: {'a.js': before, BASELINE: python_only()} for name in ('HEAD', 'main')})
    first = found.problems()
    try:
        found.update()
    except ValueError as error:
        return first, [str(error)]
    return first, found.problems() + found.loosened_since('main')


def test_a_language_enters_with_the_code_that_was_there(tmp_path):
    first, after = introduced(tmp_path, long(60), long(60))
    assert first == ['The baseline does not cover: javascript. Run "update"', 'a.js f function_lines: 60, allowed 50']
    assert after == [] and 'function_lines": 60' in (tmp_path / BASELINE).read_text(encoding='utf-8')


@pytest.mark.parametrize('now', [long(61), long(60) + long(55, 'g')], ids=['worse', 'new'])
def test_worse_and_new_code_does_not_enter_with_the_language(tmp_path, now):
    assert 'never raised' in introduced(tmp_path, long(60), now)[1][0]


def test_a_baseline_written_by_hand_does_not_get_more_than_was_there(tmp_path):
    raised = allowances.to_json({('a.js', 'f', 'function_lines'): 61})
    found = ratchet(tmp_path, {'a.js': long(61), BASELINE: raised}, commits={'main': {'a.js': long(60), BASELINE: python_only()}})
    assert found.problems() == []
    assert found.loosened_since('main') == ['a.js f function_lines: the baseline was raised from 60 to 61']


def test_a_language_cannot_leave_the_baseline(tmp_path):
    found = ratchet(tmp_path, {'a.js': long(9), BASELINE: python_only()})
    assert found.problems() == ['The baseline does not cover: javascript. Run "update"']
