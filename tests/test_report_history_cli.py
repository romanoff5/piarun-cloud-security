"""Compatibility command integration for the portable report history export."""
import json

from sqlitedict import SqliteDict

from ScoutSuite.report_tools import main


def test_history_command_writes_importable_json_and_respects_existing_files(tmp_path):
    results = {'provider_code': 'aws', 'account_id': '111111111111', 'services': {}}
    path = tmp_path / 'previous.db'
    with SqliteDict(str(path), autocommit=True) as database:
        database.update(results)
    output = tmp_path / 'history.json'
    arguments = ['history', str(path), '--output', str(output)]
    assert main(arguments) == 0
    expected = output.read_bytes()
    assert json.loads(expected) == results
    assert main(arguments) == 2
    assert output.read_bytes() == expected
