"""The new package stays apart from the inherited one, and its parts depend on each other in one direction."""
import graphlib

import pytest

from tools import pci_boundaries as boundaries


def test_the_repository_keeps_the_boundaries(capsys):
    assert boundaries.main() == 0, capsys.readouterr().out


def test_the_allowed_directions_have_no_circle():
    assert set(graphlib.TopologicalSorter(boundaries.PARTS).static_order()) == set(boundaries.PARTS)


@pytest.mark.parametrize('path, code', [
    ('piarun/model/gap.py', 'import dataclasses\nfrom .resource import Resource\nfrom piarun.model import item'),
    ('piarun/engine/run.py', 'from piarun.rules import load\nfrom ..model.item import Item'),
    ('piarun/providers/aws/s3.py', 'import boto3\nfrom botocore.exceptions import ClientError'),
    ('piarun/scan/stages.py', 'from piarun import engine, providers, report'), ('piarun/__init__.py', '"""Piarun."""'),
    ('ScoutSuite/bridge/engine.py', 'from piarun.engine import run'), ('ScoutSuite/core/fs.py', 'import piarunner'),
    ('tests/contract/adapter_new.py', 'import piarun.engine')])
def test_allowed(path, code):
    assert boundaries.problems(path, code) == []


@pytest.mark.parametrize('path, code, message', [
    ('piarun/model/gap.py', 'import ScoutSuite.core', 'piarun may not import ScoutSuite'),
    ('piarun/engine/run.py', 'def f():\n    from ScoutSuite.core import rule', 'piarun may not import ScoutSuite'),
    ('piarun/engine/run.py', 'from tools import ci', 'piarun may not import tools'),
    ('piarun/model/gap.py', 'from piarun.contracts import schema1', 'piarun.model may not import piarun.contracts'),
    ('piarun/model/gap.py', 'from ..engine import run', 'piarun.model may not import piarun.engine'),
    ('piarun/model/gap.py', 'from piarun import engine', 'piarun.model may not import piarun.engine'),
    ('piarun/report/html.py', 'import boto3', 'only piarun.providers may use an SDK, not piarun.report'),
    ('piarun/providers/aws.py', 'import importlib\nimportlib.import_module("ScoutSuite")',
     'import_module hides what is imported'),
    ('piarun/rules/load.py', 'def f():\n    from importlib import import_module as load\n    load("ScoutSuite")',
     'importlib.import_module hides what is imported'),
    ('piarun/rules/load.py', 'import importlib.util', 'importlib.util hides what is imported'),
    ('piarun/rules/load.py', 'from runpy import run_module', 'runpy.run_module hides what is imported'),
    ('piarun/helpers.py', '', 'helpers is not a part of piarun that docs/adr/0001 knows'),
    ('ScoutSuite/core/fs.py', 'from piarun.engine import run', 'only ScoutSuite/bridge/ may import piarun')])
def test_forbidden(path, code, message):
    found = boundaries.problems(path, code)
    assert len(found) == 1 and found[0].startswith(path) and found[0].endswith(message), found


def circle(**modules):
    return boundaries.circle({f'piarun/model/{name}.py': code for name, code in modules.items()})


def test_modules_that_need_each_other_are_a_circle():
    assert circle(a='from piarun.model.b import thing', b='from piarun.model import c', c='') == []
    assert circle(a='from piarun.model.b import thing', b='from piarun.model import c', c='from .a import other') == [
        'piarun modules import each other: piarun.model.a, piarun.model.b, piarun.model.c, piarun.model.a']


def test_an_import_inside_a_function_does_not_hide_a_circle():
    assert len(circle(a='import piarun.model.b', b='def f():\n    from piarun.model.a import thing')) == 1


def test_a_module_is_no_circle_with_itself_or_with_its_package():
    assert circle(__init__='from piarun.model.a import thing', a='import piarun.model.a\nimport piarun.model.unknown') == []


def test_the_command_reports_and_fails(tmp_path, capsys):
    (tmp_path / 'piarun/model').mkdir(parents=True)
    (tmp_path / 'piarun/model/gap.py').write_text('import ScoutSuite\n', encoding='utf-8')
    assert boundaries.main(tmp_path) == 1
    assert 'piarun/model/gap.py:1: piarun may not import ScoutSuite' in capsys.readouterr().out
    for name, other in (('gap', 'item'), ('item', 'gap')):
        (tmp_path / f'piarun/model/{name}.py').write_text(f'import piarun.model.{other}\n', encoding='utf-8')
    assert boundaries.main(tmp_path) == 1 and 'import each other' in capsys.readouterr().out
