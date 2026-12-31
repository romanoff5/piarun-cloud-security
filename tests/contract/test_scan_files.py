"""The files of a scan: names and form, both or none of them, and no claim that the content does not support."""
import json
from pathlib import Path
import shutil
import sqlite3

import pytest

from piarun.contracts import SchemaError, files as contract_files, from_schema_1, to_schema_1
from piarun.contracts.payload import read_exceptions, read_payload
from piarun.report.scan_files import Format, ScanFiles, write_scan
from tests.contract.mapping import report, strict
from tests.contract.test_results_files import NAMES


FORMATS = pytest.mark.parametrize('stored', Format)
EXCEPTIONS = {'s3': {'excepted': ['s3.buckets.b-1.grants.0', 's3.buckets.ä\u2028</script>']}}


def contents(folder):
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in Path(folder).rglob('*') if path.is_file()}


@pytest.fixture
def files(tmp_path):
    return ScanFiles(tmp_path, 'demo')


@FORMATS
def test_names_and_content(files, stored):
    write_scan(files, report(), EXCEPTIONS, stored)
    ending = {Format.JAVASCRIPT: 'js', Format.SQLITE: 'db'}[stored]
    assert set(contents(files.folder)) == {f'scoutsuite-results/scoutsuite_results_demo.{ending}',
                                           'scoutsuite-results/scoutsuite_exceptions_demo.js'}
    assert strict(read_payload(files.results(stored))) == strict(report())
    assert read_exceptions(files.exceptions) == EXCEPTIONS


def test_the_form_of_the_text(files):
    write_scan(files, report(), {}, Format.JAVASCRIPT)
    first, rest = files.results(Format.JAVASCRIPT).read_bytes().split(b'\n', 1)
    assert first == b'scoutsuite_results ='
    assert rest == json.dumps(report(), sort_keys=True, separators=(',', ': ')).encode('ascii') + b'\n'
    assert files.exceptions.read_bytes() == b'exceptions =\n{}\n'


def test_the_form_of_the_database(files):
    write_scan(files, report(), {}, Format.SQLITE)
    connection = sqlite3.connect(files.results(Format.SQLITE))
    rows = connection.execute('SELECT key, typeof(value), value FROM unnamed ORDER BY rowid').fetchall()
    connection.close()
    assert [row[0] for row in rows] == sorted(report()) and {row[1] for row in rows} == {'text'}
    assert {row[0]: row[2] for row in rows}['service_list'] == '["ec2","s3"]'


@FORMATS
def test_hostile_text_in_every_kind_of_field_comes_back(files, stored):
    payload = report()
    payload.update({name: name for name in NAMES if name != '\ud800'}, account_id=NAMES[6], provider_name=NAMES[-1])
    payload['services'].update({name or 'x': {name: {name: [name, {name: None}]}} for name in NAMES})
    payload['last_run'].update({name: name for name in NAMES})
    payload['collection_status']['issues'] += [{'scope': name, 'status': name, 'reason_code': name} for name in NAMES]
    write_scan(files, payload, {name: {name: NAMES} for name in NAMES}, stored)
    assert strict(read_payload(files.results(stored))) == strict(payload)
    assert read_exceptions(files.exceptions) == {name: {name: NAMES} for name in NAMES}


@FORMATS
def test_the_model_reads_what_a_scan_writes(files, stored):
    write_scan(files, report(), {}, stored)
    saved = from_schema_1(read_payload(files.results(stored)))
    assert not saved.results.is_complete and len(saved.results.inventory.gaps) == 1
    assert strict(to_schema_1(saved.results, saved.carried)) == strict(report())


class Hidden:
    """An object of an SDK that shows nothing."""


def _change(**status):
    payload = report()
    payload['collection_status'].update(status)
    return payload


@pytest.mark.parametrize('payload, field', [
    ({'services': {}}, 'collection_status'), (_change(complete=True), 'collection_status.complete'),
    (_change(status='success'), 'collection_status.complete'), (_change(complete=None), 'collection_status.complete'),
    (_change(status='success', complete=True), 'collection_status.complete'),
    ({**_change(status='success', complete=True, issues=[]), 'extra': [Hidden()]}, 'extra.0'), ([], 'results'),
    ({**report(), 'extra': float('nan')}, 'extra')])
@FORMATS
def test_what_must_not_be_written_leaves_the_earlier_files(files, payload, field, stored):
    write_scan(files, report(), EXCEPTIONS, stored)
    before = contents(files.folder)
    with pytest.raises(SchemaError) as error:
        write_scan(files, payload, {}, stored)
    assert error.value.field == field and contents(files.folder) == before


def test_an_unreadable_object_in_incomplete_results_is_written(files):
    write_scan(files, {**report(), 'extra': [Hidden()]}, {}, Format.JAVASCRIPT)
    assert read_payload(files.results(Format.JAVASCRIPT))['extra'] == [{}]


def _fails_at(monkeypatch, name, number):
    """The call with this number fails, and so does no other."""
    original, calls = getattr(contract_files.os, name), []

    def call(*arguments):
        calls.append(arguments)
        if len(calls) == number:
            raise OSError(28, 'No space left on device')
        return original(*arguments)

    monkeypatch.setattr(contract_files.os, name, call)


@pytest.mark.parametrize('fault', [('fsync', 1), ('fsync', 2), ('replace', 1), ('replace', 2)], ids=str)
@pytest.mark.parametrize('before', ['nothing', 'earlier files', 'earlier files without links'])
@FORMATS
def test_a_failure_at_any_step_leaves_all_earlier_files(files, monkeypatch, fault, before, stored):
    has_links = 'without' not in before
    if before != 'nothing':
        write_scan(files, report(), EXCEPTIONS, stored)
    present = contents(files.folder)
    if not has_links:
        monkeypatch.setattr(contract_files.os, 'link', lambda *_: (_ for _ in ()).throw(OSError(1, 'not supported')))
    _fails_at(monkeypatch, *fault)
    with pytest.raises(OSError, match='No space'):
        write_scan(files, {**report(), 'new': 1}, {}, stored)
    monkeypatch.undo()
    assert contents(files.folder) == present


def test_an_interruption_leaves_all_earlier_files(files, monkeypatch):
    write_scan(files, report(), EXCEPTIONS, Format.JAVASCRIPT)
    before = contents(files.folder)
    monkeypatch.setattr(contract_files.os, 'fsync', lambda _: (_ for _ in ()).throw(KeyboardInterrupt))
    with pytest.raises(KeyboardInterrupt):
        write_scan(files, {**report(), 'new': 1}, {}, Format.JAVASCRIPT)
    assert contents(files.folder) == before


def test_a_folder_in_the_place_of_a_file(files):
    write_scan(files, report(), EXCEPTIONS, Format.JAVASCRIPT)
    files.exceptions.unlink()
    (files.exceptions / 'inside').mkdir(parents=True)
    before = contents(files.folder)
    with pytest.raises(OSError):
        write_scan(files, {**report(), 'new': 1}, {}, Format.JAVASCRIPT)
    assert contents(files.folder) == before


def test_new_files_have_the_usual_permissions(files):
    usual = files.folder / 'usual'
    usual.touch()
    write_scan(files, report(), {}, Format.SQLITE)
    assert {path.stat().st_mode for path in (files.results(Format.SQLITE), files.exceptions)} == {usual.stat().st_mode}


def test_no_copy_is_made_where_the_file_system_has_links(files, monkeypatch):
    write_scan(files, report(), {}, Format.JAVASCRIPT)
    monkeypatch.setattr(shutil, 'copy2', lambda *_: pytest.fail('copied'))
    write_scan(files, report(), EXCEPTIONS, Format.JAVASCRIPT)
    assert read_exceptions(files.exceptions) == EXCEPTIONS
