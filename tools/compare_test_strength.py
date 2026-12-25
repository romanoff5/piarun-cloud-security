"""Show which test notices which fault, before an old test is replaced; see docs/pci/PCI-02/TEST-RETIREMENT.md.

    python tools/compare_test_strength.py ScoutSuite.core.conditions --old tests/test_a.py --new tests/test_b.py

One fault at a time is put into the functions of a module in memory, and the old and the new tests run against it. No file is
changed. The old tests may only go when every fault that they notice is also noticed by the new ones: exit code 0, otherwise 1.
"""
import _thread
import argparse
import ast
import contextlib
import copy
import importlib
import io
from pathlib import Path
import sys
import threading
import types

import pytest
from _pytest.runner import runtestprotocol


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TIMEOUT = 60  # Seconds for the old or the new tests
OPPOSITE = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt,
            ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is, ast.And: ast.Or, ast.Or: ast.And}


def _swap(operator):
    new = OPPOSITE[type(operator)]()
    return new, f'{type(operator).__name__} -> {type(new).__name__}'


def _change(node):
    """Put one fault into the node. Returns its description, or None if this kind of node has no fault."""
    match node:
        case ast.Compare() if type(node.ops[0]) in OPPOSITE:
            node.ops[0], what = _swap(node.ops[0])
        case ast.BoolOp():
            node.op, what = _swap(node.op)
        case ast.Constant(value=bool() | int() as old):
            node.value = not old if isinstance(old, bool) else old + 1
            what = f'{old} -> {node.value}'
        case ast.UnaryOp(op=ast.Not()):
            node.op, node.operand = ast.UAdd(), ast.Call(ast.Name('bool', ast.Load()), [node.operand], [])
            what = 'not removed'
        case ast.Return(value=ast.expr()):
            node.value, what = ast.Constant(None), 'returns None'
        case _:
            what = None
    return what


def _nodes(tree):
    """Nodes inside functions, always in the same order."""
    functions = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    return [node for function in functions for part in function.body for node in ast.walk(part)]


def faults(source):
    """Yields (description, changed tree) for every single fault of a source text."""
    tree = ast.parse(source)
    for number in range(len(_nodes(tree))):
        changed = copy.deepcopy(tree)
        node = _nodes(changed)[number]
        line, column = getattr(node, 'lineno', 0), getattr(node, 'col_offset', 0) + 1
        what = _change(node)
        if what:
            yield f'line {line}:{column} {what}', ast.fix_missing_locations(changed)


@contextlib.contextmanager
def _with_fault(module, tree):
    """Exchange the code of the functions, so that modules which imported them by name get the fault too."""
    namespace = dict(vars(module))
    exec(compile(tree, module.__file__, 'exec'), namespace)
    own = {name: item for name, item in vars(module).items()
           if isinstance(item, types.FunctionType) and item.__module__ == module.__name__ and not hasattr(item, '__wrapped__')}
    original = {name: function.__code__ for name, function in own.items()}
    try:
        for name, function in own.items():
            function.__code__ = namespace[name].__code__
        yield
    finally:
        for name, function in own.items():
            function.__code__ = original[name]


class Comparison:
    """Runs the collected tests again for every fault. One session, because collecting is much slower than running."""

    def __init__(self, module_name, old, new):
        self.module_name, self.old, self.new = module_name, old, new
        self.rows = []

    @staticmethod
    def _items(session, files):
        wanted = {Path(name).resolve() for name in files}
        return [item for item in session.items if item.path in wanted]

    def _first_failure(self, items):
        """The first test that fails, or None. A test that no longer ends is a failure as well."""
        timer, current = threading.Timer(TIMEOUT, _thread.interrupt_main), None
        timer.start()
        try:
            for current in items:
                if any(report.failed for report in runtestprotocol(current, nextitem=None, log=False)):
                    return current.nodeid
        except KeyboardInterrupt:
            return current.nodeid
        finally:
            timer.cancel()
        return None

    def pytest_runtestloop(self, session):
        module = importlib.import_module(self.module_name)
        groups = [self._items(session, files) for files in (self.old, self.new)]
        for items in groups * 2:  # Twice, because a test that changes its own data would fail later without a fault.
            broken = self._first_failure(items)
            if broken or not items:
                raise pytest.UsageError(f'Fails without a fault, or not found: {broken}')
        for description, tree in faults(Path(module.__file__).read_text(encoding='utf-8')):
            with _with_fault(module, tree):
                self.rows.append((description, *(self._first_failure(items) for items in groups)))
        return True


def compare(module_name, old, new):
    """[(fault, first old test that notices it, first new test that notices it)]"""
    comparison = Comparison(module_name, old, new)
    with contextlib.redirect_stdout(io.StringIO()) as output:
        code = pytest.main(['-q', '-p', 'no:cacheprovider', '-W', 'ignore', *old, *new], plugins=[comparison])
    if code != pytest.ExitCode.OK and not comparison.rows:
        raise RuntimeError(f'The tests did not run, exit code {code}: {output.getvalue()[-2000:]}')
    return comparison.rows


def report(rows):
    """Prints the result. Returns the number of faults that only the old tests notice."""
    old, new = {row for row in rows if row[1]}, {row for row in rows if row[2]}
    print(f'{len(rows)} faults. Noticed by the old tests: {len(old)}, by the new tests: {len(new)}, '
          f'by neither: {len(rows) - len(old | new)}')
    lost = [row for row in rows if row in old - new]
    for fault, test, _ in lost:
        print(f'LOST {fault}, noticed by {test}')
    for fault, *_ in (row for row in rows if row not in old | new):
        print(f'UNNOTICED {fault}')
    return len(lost)


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('module')
    parser.add_argument('--old', nargs='+', required=True)
    parser.add_argument('--new', nargs='+', required=True)
    args = parser.parse_args(arguments)
    return int(report(compare(args.module, args.old, args.new)) > 0)


if __name__ == '__main__':
    raise SystemExit(main())
