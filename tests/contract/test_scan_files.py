"""The files of a scan: names and form, both or none of them, and no claim that the content does not support."""
import json
from pathlib import Path
import shutil
import sqlite3

import pytest

from piarun.contracts import SchemaError, files as contract_files, from_schema_1, to_schema_1
from piarun.contracts.payload import read_exceptions, read_payload
from piarun.report.scan_files import Content, Format, ScanFiles, write_scan
from tests.contract.mapping import report, strict
from tests.contract.test_results_files import NAMES


EXCEPTIONS = {'s3': {'excepted': ['s3.buckets.b-1.grants.0', 's3.buckets.ä\u2028</script>']}}


def contents(folder):
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in Path(folder).rglob('*') if path.is_file()}


@pytest.fixture(params=Format)
def files(tmp_path, request):
    return ScanFiles(tmp_path, 'demo', request.param)


def write(files, collected, exceptions=None, errors=(), **options):
    write_scan(files, Content(collected, exceptions or {}, list(errors)), **options)


def test_names_and_content(files):
    write(files, report(), EXCEPTIONS)
    ending = {Format.JAVASCRIPT: 'js', Format.SQLITE: 'db'}[files.stored]
    assert set(contents(files.folder)) == {f'scoutsuite-results/scoutsuite_results_demo.{ending}',
                                           'scoutsuite-results/scoutsuite_exceptions_demo.js'}
    assert strict(read_payload(files.results)) == strict(report())
    assert read_exceptions(files.exceptions) == EXCEPTIONS


def test_the_form_of_the_text(tmp_path):
    files = ScanFiles(tmp_path, 'demo')
    write(files, report())
    first, rest = files.results.read_bytes().split(b'\n', 1)
    assert first == b'scoutsuite_results ='
    assert rest == json.dumps(report(), sort_keys=True, separators=(',', ': ')).encode('ascii') + b'\n'
    assert files.exceptions.read_bytes() == b'exceptions =\n{}\n'


def test_errors_have_a_file_only_if_there_are_any(files):
    write(files, report(), errors=[{'service': 's3', 'exception': 'Größe', 'additional_details': Hidden()}])
    assert files.errors.read_bytes() == (b'[\n    {\n        "additional_details": {},\n        "exception": "Gr\\u00f6\\u00dfe",\n'
                                         b'        "service": "s3"\n    }\n]\n')


def test_the_text_for_a_person(tmp_path):
    files = ScanFiles(tmp_path, 'demo')
    write(files, report(), EXCEPTIONS, indent=4)
    assert files.exceptions.read_text(encoding='ascii').startswith('exceptions =\n{\n    "s3": {\n')
    assert strict(read_payload(files.results)) == strict(report())


def test_a_file_that_the_user_keeps(files):
    write(files, report(), EXCEPTIONS)
    before, asked = contents(files.folder), []
    write(files, {**report(), 'new': 1}, errors=['one'], wanted=lambda path: asked.append(path) or path == files.errors)
    assert asked == [files.results, files.exceptions, files.errors]
    after = contents(files.folder)
    assert after.pop('scoutsuite-results/scoutsuite_errors_demo.json') and after == before


def test_the_form_of_the_database(tmp_path):
    files = ScanFiles(tmp_path, 'demo', Format.SQLITE)
    write(files, report())
    connection = sqlite3.connect(files.results)
    rows = connection.execute('SELECT key, typeof(value), value FROM unnamed ORDER BY rowid').fetchall()
    connection.close()
    assert [row[0] for row in rows] == sorted(report()) and {row[1] for row in rows} == {'text'}
    assert {row[0]: row[2] for row in rows}['service_list'] == '["ec2","s3"]'


def test_hostile_text_in_every_kind_of_field_comes_back(files):
    payload = report()
    payload.update({name: name for name in NAMES if name != '\ud800'}, account_id=NAMES[6], provider_name=NAMES[-1])
    payload['services'].update({name or 'x': {name: {name: [name, {name: None}]}} for name in NAMES})
    payload['last_run'].update({name: name for name in NAMES})
    payload['collection_status']['issues'] += [{'scope': name, 'status': name, 'reason_code': name} for name in NAMES]
    write(files, payload, {name: {name: NAMES} for name in NAMES})
    assert strict(read_payload(files.results)) == strict(payload)
    assert read_exceptions(files.exceptions) == {name: {name: NAMES} for name in NAMES}


def test_the_model_reads_what_a_scan_writes(files):
    write(files, report())
    saved = from_schema_1(read_payload(files.results))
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
def test_what_must_not_be_written_leaves_the_earlier_files(files, payload, field):
    write(files, report(), EXCEPTIONS)
    before = contents(files.folder)
    with pytest.raises(SchemaError) as error:
        write(files, payload, {})
    assert error.value.field == field and contents(files.folder) == before


def test_an_unreadable_object_in_incomplete_results_is_written(files):
    write(files, {**report(), 'extra': [Hidden()]}, {})
    assert read_payload(files.results)['extra'] == [{}]


def _fails_at(monkeypatch, name, number):
    """The call with this number fails, and so does no other."""
    original, calls = getattr(contract_files.os, name), []

    def call(*arguments):
        calls.append(arguments)
        if len(calls) == number:
            raise OSError(28, 'No space left on device')
        return original(*arguments)

    monkeypatch.setattr(contract_files.os, name, call)


@pytest.mark.parametrize('fault', [(name, number) for name in ('fsync', 'replace') for number in (1, 2, 3)], ids=str)
@pytest.mark.parametrize('before', ['nothing', 'earlier files', 'earlier files without links'])
def test_a_failure_at_any_step_leaves_all_earlier_files(files, monkeypatch, fault, before):
    has_links = 'without' not in before
    if before != 'nothing':
        write(files, report(), EXCEPTIONS, ['earlier'])
    present = contents(files.folder)
    if not has_links:
        monkeypatch.setattr(contract_files.os, 'link', lambda *_: (_ for _ in ()).throw(OSError(1, 'not supported')))
    _fails_at(monkeypatch, *fault)
    with pytest.raises(OSError, match='No space'):
        write(files, {**report(), 'new': 1}, {}, ['new'])
    monkeypatch.undo()
    assert contents(files.folder) == present


def test_an_interruption_leaves_all_earlier_files(files, monkeypatch):
    write(files, report(), EXCEPTIONS)
    before = contents(files.folder)
    monkeypatch.setattr(contract_files.os, 'fsync', lambda _: (_ for _ in ()).throw(KeyboardInterrupt))
    with pytest.raises(KeyboardInterrupt):
        write(files, {**report(), 'new': 1}, {})
    assert contents(files.folder) == before


def test_a_folder_in_the_place_of_a_file(files):
    write(files, report(), EXCEPTIONS)
    files.exceptions.unlink()
    (files.exceptions / 'inside').mkdir(parents=True)
    before = contents(files.folder)
    with pytest.raises(OSError):
        write(files, {**report(), 'new': 1}, {})
    assert contents(files.folder) == before


def test_new_files_have_the_usual_permissions(files):
    usual = files.folder / 'usual'
    usual.touch()
    write(files, report())
    assert {path.stat().st_mode for path in (files.results, files.exceptions)} == {usual.stat().st_mode}


def test_no_copy_is_made_where_the_file_system_has_links(files, monkeypatch):
    write(files, report())
    monkeypatch.setattr(shutil, 'copy2', lambda *_: pytest.fail('copied'))
    write(files, report(), EXCEPTIONS)
    assert read_exceptions(files.exceptions) == EXCEPTIONS
