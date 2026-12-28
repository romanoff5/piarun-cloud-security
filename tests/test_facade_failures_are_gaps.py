"""Reads the source of every AWS facade: a failed listing must not look like an empty one."""
import ast

from tests.fixtures import ROOT

FACADES = [path for package in ('ScoutSuite', 'piarun')
           for path in sorted((ROOT / package / 'providers/aws/facade').glob('*.py'))]
MESSAGES = ('print_exception', 'report_failure', '_report(')


def test_no_facade_returns_an_empty_list_for_an_unrecorded_error():
    """Static gate for new facades: log-and-return-empty needs a recorded gap."""
    offenders = []
    assert {path.parts[-5] for path in FACADES} == {'ScoutSuite', 'piarun'}
    for path in FACADES:
        source = path.read_text(encoding='utf-8')
        for handler in (node for node in ast.walk(ast.parse(source)) if isinstance(node, ast.ExceptHandler)):
            text = ast.get_source_segment(source, handler)
            empties = any(
                isinstance(node, (ast.Return, ast.Assign)) and isinstance(node.value, ast.List) and not node.value.elts
                or isinstance(node, ast.Call) and getattr(node.func, 'id', '') == 'IncompleteList'
                for node in ast.walk(handler))
            # Config re-reads its recorders after a pagination error, which is already recorded.
            if path.name == 'config_recorders.py' and 'Unable to describe Config recorders' in text:
                continue
            if empties and any(message in text for message in MESSAGES) and not any(
                    recorded in text for recorded in ('record_', '_issue(', '_record(')):
                offenders.append(f'{path.name}:{handler.lineno}')
    assert offenders == []
