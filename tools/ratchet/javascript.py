"""Measure JavaScript with the parser tree-sitter. docs/architecture-ratchet.md defines every metric and gives an example."""
import collections
import re

from tree_sitter import Language, Parser
import tree_sitter_javascript


FUNCTIONS = frozenset(('function_declaration', 'function_expression', 'arrow_function', 'method_definition',
                       'generator_function', 'generator_function_declaration'))
SCOPES = FUNCTIONS | {'class_declaration', 'class'}
LOOPS = frozenset(('for_statement', 'for_in_statement', 'while_statement', 'do_statement'))
NESTED_COST = LOOPS | {'catch_clause', 'ternary_expression', 'switch_statement'}
BRANCHES = LOOPS | {'if_statement', 'catch_clause', 'switch_case'}
BLOCKS = LOOPS | {'if_statement', 'try_statement', 'switch_statement', 'with_statement'}
LOGICAL = ('&&', '||', '??')
# A function without a name of its own gets the one of the place that holds it: {type of the place: its field with the name}
PLACES = {'variable_declarator': 'name', 'assignment_expression': 'left', 'pair': 'key', 'field_definition': 'property'}
_PARSER = Parser(Language(tree_sitter_javascript.language()))


def _parse(path, text):
    """The parser goes on after an error and leaves things out, so a file with one must not look measured."""
    root = _PARSER.parse(text.encode('utf-8')).root_node
    if root.has_error:
        raise SyntaxError(f'{path}: JavaScript that cannot be read near line {_first_error(root).start_point.row + 1}')
    return root


def _first_error(node):
    inner = next((child for child in node.children if child.has_error or child.is_missing), None)
    return node if inner is None or node.is_error else _first_error(inner)


def _text(node):
    return node.text.decode('utf-8')


def _is_else_if(node):
    return node.type == 'if_statement' and node.parent.type == 'else_clause'


def _operator(node):
    operator = node.child_by_field_name('operator') if node.type == 'binary_expression' else None
    return operator.type if operator and operator.type in LOGICAL else ''


def _cost(node, depth):
    if node.type == 'if_statement':
        return 1 if _is_else_if(node) else 1 + depth
    if node.type == 'else_clause':
        return int(not any(map(_is_else_if, node.named_children)))
    if node.type in NESTED_COST:
        return 1 + depth
    return int(_operator(node) not in ('', _operator(node.parent)))


def _cognitive(node, depth):
    inner = depth + (node.type in NESTED_COST | FUNCTIONS)
    total = _cost(node, depth)
    for child in node.named_children:
        branch = node.type == 'if_statement' and child.type != 'else_clause' and child != node.child_by_field_name('condition')
        branch |= node.type == 'else_clause' and not _is_else_if(child)
        total += _cognitive(child, inner + branch)
    return total


def _own(node):
    """Everything in a function that does not belong to a function or class inside it."""
    for child in node.named_children:
        if child.type not in SCOPES:
            yield child
            yield from _own(child)


def _nesting(node, depth=0):
    inner = (child for child in node.named_children if child.type not in SCOPES)
    return max([depth, *(_nesting(child, depth + (child.type in BLOCKS and not _is_else_if(child))) for child in inner)])


def _parameters(function):
    listed = function.child_by_field_name('parameters')
    if listed is None:
        return 1  # An arrow function with one name and no brackets.
    return sum(child.type not in ('rest_pattern', 'comment') for child in listed.named_children)


def _measure_symbol(node):
    lines = node.end_point.row - node.start_point.row + 1
    if node.type not in FUNCTIONS:
        return {'class_lines': lines}
    return {'function_lines': lines, 'cyclomatic': 1 + sum(child.type in BRANCHES for child in _own(node)),
            'cognitive': sum(_cognitive(child, 0) for child in node.named_children),
            'nesting': _nesting(node), 'parameters': _parameters(node)}


def _name(node):
    place = node.parent
    named = node.child_by_field_name('name')
    if named is None and place.type in PLACES:
        named = place.child_by_field_name(PLACES[place.type])
    if named is not None:
        return re.sub(r'\s+', ' ', _text(named))
    if place.type != 'arguments':
        return 'anonymous'
    called = place.parent.child_by_field_name('function') or place.parent.child_by_field_name('constructor')
    return _text(called.child_by_field_name('property') or called).split('\n')[0] + '()'


def _symbols(node, prefix=''):
    """(qualified name, node) of every function and class, outer ones first."""
    for child in node.named_children:
        name = prefix + _name(child) if child.type in SCOPES else ''
        if name:
            yield name, child
        yield from _symbols(child, name + '.' if name else prefix)


def symbols(path, text):
    """Like _symbols, but a name that is there again gets a number."""
    seen = collections.Counter()
    for name, node in _symbols(_parse(path, text)):
        seen[name] += 1
        yield name if seen[name] == 1 else f'{name}#{seen[name]}', node


def measure(path, text):
    """{function or class: {metric: value}}"""
    return {name: _measure_symbol(node) for name, node in symbols(path, text)}


def contents(path, text):
    """{function or class: its text without its own name}"""
    found = {}
    for name, node in symbols(path, text):
        source, own = _text(node), node.child_by_field_name('name')
        found[name] = source.replace(_text(own), '', 1) if own is not None else source
    return found
