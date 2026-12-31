"""Measure source code. docs/architecture-ratchet.md defines every metric and gives an example."""
import ast
import collections
import re

from mccabe import PathGraphingAstVisitor

from tools.ratchet import javascript


LIMITS = {'file_lines': 200, 'function_lines': 50, 'class_lines': 150, 'cyclomatic': 10, 'cognitive': 15, 'nesting': 4,
          'parameters': 5}
FILE = ''  # The symbol that stands for the whole file.
LANGUAGES = {'javascript': ('.js', '.mjs', '.cjs'), 'python': ('.py',)}  # With metrics for functions and classes.
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
SCOPES = (*FUNCTIONS, ast.ClassDef)
NESTED_COST = (ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.IfExp, ast.Match)
BLOCKS = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.TryStar, ast.With, ast.AsyncWith, ast.Match)


def _is_elif(node):
    return len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If)


def _cognitive(node, depth):
    if isinstance(node, ast.If):
        return _branches(node, depth, 1 + depth)
    cost = 1 + depth if isinstance(node, NESTED_COST) else int(isinstance(node, ast.BoolOp))
    inner = depth + isinstance(node, (*NESTED_COST, *FUNCTIONS, ast.Lambda))
    return cost + sum(_cognitive(child, inner) for child in ast.iter_child_nodes(node))


def _branches(node, depth, cost):
    cost += _cognitive(node.test, depth) + sum(_cognitive(child, depth + 1) for child in node.body)
    if _is_elif(node):
        return cost + _branches(node.orelse[0], depth, 1)
    return cost + bool(node.orelse) + sum(_cognitive(child, depth + 1) for child in node.orelse)


def _nesting(node, depth=0):
    deepest = depth
    for child in ast.iter_child_nodes(node):
        if not isinstance(child, SCOPES):
            continues = isinstance(node, ast.If) and _is_elif(node) and child is node.orelse[0]
            deepest = max(deepest, _nesting(child, depth + (isinstance(child, BLOCKS) and not continues)))
    return deepest


def _cyclomatic(function):
    visitor = PathGraphingAstVisitor()
    visitor.preorder(function, visitor)
    graph, = visitor.graphs.values()
    return graph.complexity()


def _parameters(function):
    names = function.args.posonlyargs + function.args.args + function.args.kwonlyargs
    return sum(1 for argument in names if argument.arg not in ('self', 'cls'))


def _measure_symbol(node):
    lines = node.end_lineno - node.lineno + 1
    if isinstance(node, ast.ClassDef):
        return {'class_lines': lines}
    return {'function_lines': lines, 'cyclomatic': _cyclomatic(node), 'nesting': _nesting(node),
            'cognitive': sum(_cognitive(child, 0) for child in node.body), 'parameters': _parameters(node)}


def _symbols(node, prefix=''):
    """(qualified name, node) of every function and class, outer ones first."""
    for child in ast.iter_child_nodes(node):
        name = prefix + child.name if isinstance(child, SCOPES) else ''
        if name:
            yield name, child
        yield from _symbols(child, name + '.' if name else prefix)


def _numbered(tree):
    """Like _symbols, but a name that is defined again, such as a property setter, gets a number."""
    seen = collections.Counter()
    for name, node in _symbols(tree):
        seen[name] += 1
        yield name if seen[name] == 1 else f'{name}#{seen[name]}', node


def count_lines(text):
    """Physical lines, also a last one without a line break."""
    return text.count('\n') + (text != '' and not text.endswith('\n'))


def measure(path, text):
    """{symbol: {metric: value}}. Files in other languages than LANGUAGES have a length only."""
    found = {FILE: {'file_lines': count_lines(text)}}
    if path.endswith('.py'):
        found.update((name, _measure_symbol(node)) for name, node in _numbered(ast.parse(text, path)))
    if path.endswith(LANGUAGES['javascript']):
        found.update(javascript.measure(path, text))
    return found


def violations(path, text):
    """Like measure, but only the values above their limit."""
    above = {symbol: {metric: value for metric, value in values.items() if value > LIMITS[metric]}
             for symbol, values in measure(path, text).items()}
    return {symbol: values for symbol, values in above.items() if values}


def contents(path, text):
    """{symbol: its text without name, indentation and empty lines}, to recognize code that only moved."""
    found = {FILE: _plain(text)}
    if path.endswith('.py'):
        lines = text.split('\n')
        for name, node in _numbered(ast.parse(text, path)):
            source = _plain('\n'.join(lines[node.lineno - 1:node.end_lineno]))
            found[name] = re.sub(r'\b(def|class) \w+', r'\1', source, count=1)
    if path.endswith(LANGUAGES['javascript']):
        found.update((name, _plain(source)) for name, source in javascript.contents(path, text).items())
    return found


def _plain(text):
    return '\n'.join(line.strip() for line in text.splitlines() if line.strip())
