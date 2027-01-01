"""Defensive checks of the local report server that require no sockets."""
import contextlib
from email.message import Message
import pickle
from pathlib import Path
import sqlite3
from types import SimpleNamespace

import pytest

from piarun.contracts.checks import SchemaError
from piarun.contracts.json_text import Limits
from piarun.contracts.sqlite import SqliteResultLimits, open_results
from piarun.report.http_data import ResponseError, result_response
from piarun.report.http_files import ReportFiles
from piarun.report import http_server
from piarun.report.http_server import _ReportHandler, create_server


def _database(path, statements):
    with contextlib.closing(sqlite3.connect(path)) as database, database:
        database.executescript(statements)
    return path


def test_non_loopback_bind_is_refused_before_opening_a_report():
    with pytest.raises(ValueError, match='loopback'):
        create_server(Path('missing.db'), '192.0.2.1', 12345)


def test_standalone_command_uses_the_named_report_without_a_provider(monkeypatch):
    calls = []
    monkeypatch.setattr(http_server, 'serve', lambda *args: calls.append(args))
    http_server.main(['sample.db', '--port', '0'])
    assert calls == [('sample.db', '127.0.0.1', 0)]


def test_missing_or_unexpected_authority_is_rejected():
    header = Message()
    request = SimpleNamespace(headers=header, server=SimpleNamespace(authorities={'localhost:8765'}))
    with pytest.raises(ResponseError) as missing:
        _ReportHandler._checked_host(request)
    assert missing.value.status == 403
    header['Host'] = 'localhost:8765'
    _ReportHandler._checked_host(request)
    header['Origin'] = 'http://127.0.0.1:8765'
    with pytest.raises(ResponseError) as different:
        _ReportHandler._checked_host(request)
    assert different.value.status == 403


def test_unrecognized_old_value_fails_closed(tmp_path):
    database = _database(tmp_path / 'fixture.db', '''
        CREATE TABLE unnamed (key TEXT PRIMARY KEY, value BLOB);
        INSERT INTO unnamed VALUES ('account_id', '"123456789012"'), ('services', x'8004');
    ''')
    assert result_response(database, 'full', 'key=account_id') == b'{"data":"123456789012"}'
    with pytest.raises(SchemaError, match='not the data of an old report'):
        result_response(database, 'summary', '')


def test_result_table_cannot_be_a_view(tmp_path):
    database = _database(tmp_path / 'fixture.db', '''
        CREATE VIEW unnamed AS SELECT 'account_id' AS key, '"123456789012"' AS value;
    ''')
    with pytest.raises(SchemaError, match='has not the table'):
        with open_results(database):
            pytest.fail('A view was accepted as an SQLite result table')


@pytest.mark.parametrize('storage', ['json', 'historical'])
@pytest.mark.parametrize('dimension', ['depth', 'size', 'node'])
def test_excessive_fields_are_rejected_without_affecting_other_fields(tmp_path, storage, dimension):
    database = _database(tmp_path / 'fixture.db', 'CREATE TABLE unnamed (key TEXT PRIMARY KEY, value BLOB);')
    raw = '[[[0, 0, 0]]]' if storage == 'json' else pickle.dumps([[[0, 0, 0]]], protocol=4)
    with contextlib.closing(sqlite3.connect(database)) as connection, connection:
        connection.executemany('INSERT INTO unnamed VALUES (?, ?)', [('okay', '0'), ('large', raw)])
    limits = SqliteResultLimits(Limits(depth=2 if dimension == 'depth' else 96),
                               field_bytes=5 if dimension == 'size' else 128 * 1024,
                               field_nodes=4 if dimension == 'node' else 100)
    with open_results(database, limits) as values:
        assert values['okay'] == 0
        with pytest.raises(SchemaError, match='depth|levels' if dimension == 'depth' else dimension):
            values['large']


def test_file_allowlist_serves_named_html_and_rejects_unrelated_bytes(tmp_path):
    files = ReportFiles(tmp_path / 'scoutsuite_results_Example Report.db')
    assert files.page_url == 'Example%20Report.html'
    (tmp_path / 'Example Report.html').write_bytes(b'<html>example</html>')
    (tmp_path / 'unrelated.html').write_bytes(b'<html>unrelated</html>')
    assert files.response(files.page_url) == ('text/html; charset=utf-8', b'<html>example</html>')
    with pytest.raises(ResponseError) as unrelated:
        files.response('unrelated.html')
    assert unrelated.value.status == 404


def test_archived_wal_report_is_read_without_creating_sidecars(tmp_path):
    database = _database(tmp_path / 'fixture.db', 'CREATE TABLE unnamed (key TEXT PRIMARY KEY, value BLOB);')
    with contextlib.closing(sqlite3.connect(database)) as connection, connection:
        assert connection.execute('PRAGMA journal_mode = WAL').fetchone() == ('wal',)
        connection.execute("INSERT INTO unnamed VALUES ('account_id', '123')")
        connection.commit()
        with pytest.raises(SchemaError, match='uncheckpointed'):
            with open_results(database):
                pytest.fail('A report with an outstanding journal was accepted')
    paths = sorted(path.name for path in tmp_path.iterdir())
    with open_results(database) as fields:
        assert fields['account_id'] == 123
    assert sorted(path.name for path in tmp_path.iterdir()) == paths == ['fixture.db']


def test_rollback_mode_read_observes_committed_snapshot(tmp_path):
    database = _database(tmp_path / 'fixture.db', """
        CREATE TABLE unnamed (key TEXT PRIMARY KEY, value BLOB);
        INSERT INTO unnamed VALUES ('account_id', '123');
    """)
    with contextlib.closing(sqlite3.connect(database)) as connection, connection:
        connection.execute("UPDATE unnamed SET value = '456' WHERE key = 'account_id'")
        assert database.with_name('fixture.db-journal').exists()
        with open_results(database) as fields:
            assert fields['account_id'] == 123
    with open_results(database) as fields:
        assert fields['account_id'] == 456
