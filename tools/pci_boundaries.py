"""Check who may import whom: the new package piarun, its parts, and the inherited package ScoutSuite.

docs/adr/0001-separate-package-with-a-bridge.md gives the reasons. Reads source code only and runs none of it.
"""
import ast
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
# part of piarun: other parts that it may import. No two parts may import each other, directly or in a circle.
PARTS = {
    'model': (), 'contracts': ('model',), 'legacy': ('model', 'contracts'), 'rules': ('model',), 'engine': ('model', 'rules'),
    'providers': ('model',), 'report': ('model', 'contracts'),
    'scan': ('model', 'contracts', 'legacy', 'rules', 'engine', 'providers', 'report')}
NEVER = ('ScoutSuite', 'tools', 'tests')
SDKS = ('boto3', 'botocore', 'azure', 'msrestazure', 'google', 'googleapiclient', 'kubernetes', 'oci', 'aliyunsdkcore')
BRIDGE = 'ScoutSuite/bridge/'  # The only place of the inherited package that may use the new one.
DYNAMIC = ('__import__', 'import_module', 'exec', 'eval')


def _imported(node, package):
    """Full names that an import statement asks for. package: the names of the folders of the file."""
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if not isinstance(node, ast.ImportFrom):
        return []
    base = package[:len(package) - node.level + 1] if node.level else []
    module = '.'.join([*base, *([node.module] if node.module else [])])
    return [f'{module}.{alias.name}' for alias in node.names]


def _called(node):
    if not isinstance(node, ast.Call):
        return ''
    return getattr(node.func, 'id', '') or getattr(node.func, 'attr', '')


def _objection(part, name):
    """Why a part of piarun may not import a name, or an empty string."""
    top, *rest = name.split('.')
    if top in NEVER:
        return f'piarun may not import {top}'
    if top in SDKS and part != 'providers':
        return f'only piarun.providers may use an SDK, not piarun.{part}'
    if top == 'piarun' and rest and rest[0] != part and rest[0] not in PARTS.get(part, ()):
        return f'piarun.{part} may not import piarun.{rest[0]}'
    return ''


def _new_code(path, tree):
    package = path.split('/')[:-1]
    part = path.split('/')[1].removesuffix('.py')
    if part not in (*PARTS, '__init__'):
        yield 1, f'{part} is not a part of piarun that docs/adr/0001 knows'
    for node in ast.walk(tree):
        if _called(node) in DYNAMIC:
            yield node.lineno, f'{_called(node)} hides what is imported'
        for name in _imported(node, package):
            if objection := _objection(part, name):
                yield node.lineno, objection


def _inherited_code(path, tree):
    for node in ast.walk(tree):
        if any(name.split('.')[0] == 'piarun' for name in _imported(node, path.split('/')[:-1])):
            yield node.lineno, f'only {BRIDGE} may import piarun'


def problems(path, text):
    """Messages for one file, given by its path in the repository."""
    if path.startswith('piarun/'):
        check = _new_code
    elif path.startswith('ScoutSuite/') and not path.startswith(BRIDGE):
        check = _inherited_code
    else:
        return []
    return [f'{path}:{line}: {message}' for line, message in sorted(set(check(path, ast.parse(text, path))))]


def main(root=ROOT):
    found = [problem for top in ('piarun', 'ScoutSuite') for path in sorted((root / top).rglob('*.py'))
             for problem in problems(path.relative_to(root).as_posix(), path.read_text(encoding='utf-8-sig'))]
    print(*found, f'Import boundaries: {len(found)} problems', sep='\n')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
