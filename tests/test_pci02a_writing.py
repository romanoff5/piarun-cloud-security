"""PCI-02A: results are written completely or not at all (D-03), and always as UTF-8 (D-08)."""
import ast
import builtins
import json
from pathlib import Path

import pytest

from piarun.contracts import files as contract_files
from ScoutSuite.output import atomic_file, html
from ScoutSuite.output.result_encoder import JavaScriptEncoder, SqlLiteEncoder
from tests.contract import adapter_current as scanner
from tests.contract.aws_account import SyntheticAccount
from tests.fixtures import ROOT


ENCODERS = [JavaScriptEncoder, SqlLiteEncoder]
EARLIER = {'services': {'s3': {'buckets': {'one': {'name': 'one'}}}}}


def folder(root):
    return root / 'scoutsuite-results'


def contents(root):
    """Every file of a folder with its bytes."""
    return {path.name: path.read_bytes() for path in folder(root).iterdir()}


@pytest.fixture(params=ENCODERS)
def encoder(request, tmp_path):
    encoder = request.param('demo', str(tmp_path))
    encoder.save_to_file(EARLIER, 'RESULTS', True, False)
    return encoder


def fail(*_, **__):
    raise OSError(28, 'No space left on device')


@pytest.mark.parametrize('payload', [{'services': object.__new__(type('Slots', (), {'__slots__': ()}))},
                                     {'services': float('nan')}, ['not a mapping']])
def test_unusable_results_leave_the_earlier_file(encoder, tmp_path, payload):
    before = contents(tmp_path)
    with pytest.raises((TypeError, ValueError)):
        encoder.save_to_file(payload, 'RESULTS', True, False)
    assert contents(tmp_path) == before


@pytest.mark.parametrize('stage', ['fsync', 'replace'])
def test_a_full_disk_leaves_the_earlier_file(encoder, tmp_path, monkeypatch, stage):
    before = contents(tmp_path)
    monkeypatch.setattr(atomic_file.os, stage, fail)
    with pytest.raises(OSError):
        encoder.save_to_file({'services': {}}, 'RESULTS', True, False)
    monkeypatch.undo()
    assert contents(tmp_path) == before
    assert encoder.load_from_file('RESULTS')['services'] == EARLIER['services']


def test_a_short_file_is_noticed(tmp_path, monkeypatch):
    monkeypatch.setattr(atomic_file.os.path, 'getsize', lambda path: 3)
    with pytest.raises(OSError, match='completely'):
        atomic_file.write_text(tmp_path / 'file.js', 'long enough')
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize('answer, kept', [('n', True), ('y', False)])
def test_the_user_decides_about_an_existing_file(encoder, tmp_path, monkeypatch, answer, kept):
    before = contents(tmp_path)
    monkeypatch.setattr(builtins, 'input', lambda: answer)
    assert encoder.save_to_file({'services': {}}, 'RESULTS', False, False) is not kept
    assert (contents(tmp_path) == before) is kept


@pytest.mark.parametrize('result_format', ['json', 'sqlite'])
@pytest.mark.parametrize('broken', ['RESULTS', 'EXCEPTIONS', 'page'])
def test_a_failed_write_ends_the_scan_with_109(tmp_path, monkeypatch, result_format, broken):
    account = SyntheticAccount({})
    assert scanner.scan_aws(account, ['sqs'], tmp_path, result_format=result_format).exit_code == 0
    before = contents(tmp_path)
    if broken == 'page':
        monkeypatch.setattr(html, 'write_text', fail)
    else:
        original = contract_files.os.replace
        monkeypatch.setattr(contract_files.os, 'replace', lambda source, target: (
            fail() if f'scoutsuite_{broken.lower()}_' in Path(target).name else original(source, target)))
    run = scanner.scan_aws(account, ['sqs'], tmp_path, result_format=result_format, strict_completeness=True)
    assert run.exit_code == 109
    assert set(contents(tmp_path)) == set(before) and (tmp_path / 'synthetic.html').stat().st_size > 1000
    if broken != 'page':  # Results and exceptions belong together.
        assert contents(tmp_path) == before


def test_text_outside_ascii_survives(tmp_path):
    path = tmp_path / 'exceptions.js'
    path.write_bytes('exceptions =\n{"s3": {"rule": ["s3.buckets.Größe-日本"]}}'.encode())
    loaded = JavaScriptEncoder().load_from_file('EXCEPTIONS', str(path), True)
    assert loaded == {'s3': {'rule': ['s3.buckets.Größe-日本']}}
    encoder = JavaScriptEncoder('demo', str(tmp_path))
    encoder.save_to_file(loaded, 'EXCEPTIONS', True, False)
    written = (folder(tmp_path) / 'scoutsuite_exceptions_demo.js').read_bytes()
    assert written.startswith(b'exceptions =\n') and json.loads(written.partition(b'\n')[2]) == loaded


def opens_text_without_encoding(node):
    if not isinstance(node, ast.Call) or getattr(node.func, 'id', None) != 'open':
        return False
    mode = next((value.value for value in node.args[1:2] if isinstance(value, ast.Constant)), 'r')
    return 'b' not in mode and not any(keyword.arg == 'encoding' for keyword in node.keywords)


def test_every_text_file_is_opened_with_a_named_encoding():
    unnamed = [f'{path.relative_to(ROOT).as_posix()}:{node.lineno}'
               for package in ('ScoutSuite', 'piarun') for path in sorted((ROOT / package).rglob('*.py'))
               for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))) if opens_text_without_encoding(node)]
    assert unnamed == []
