"""The way back: with --engine inherited, exit codes, files and reports are as before. Options and parameters are only added."""
import json

import pytest

from tests.default_output import GROUPS, RECORD, SCANS, assets_of, inherited_output, interfaces, summary_of


BEFORE = json.loads(RECORD.read_text(encoding='utf-8'))


def test_every_scan_has_recorded_values():
    assert set(BEFORE['scans']) == set(SCANS)
    assert {scan['exit_code'] for scan in BEFORE['scans'].values()} == {0, 102, 104, 200, 201}


@pytest.mark.parametrize('scan', SCANS)
def test_a_scan_leaves_the_same_as_before(tmp_path, scan):
    before, now = BEFORE['scans'][scan], summary_of(scan, tmp_path)
    assert (now['exit_code'], now['files']) == (before['exit_code'], before['files'])
    changed = {name for name in {**before['parts'], **now['parts']} if before['parts'].get(name) != now['parts'].get(name)}
    assert changed == set(), 'See tests/default_output.py for the way to compare'
    if scan == GROUPS[0]:
        assert assets_of(tmp_path) == BEFORE['assets']


@pytest.mark.parametrize('name', BEFORE['interfaces'])
def test_options_and_parameters_are_only_added(name):
    assert set(BEFORE['interfaces'][name]) - set(interfaces()[name]) == set()


def test_times_are_the_only_thing_that_is_left_out(tmp_path):
    _, _, parts = inherited_output('refused', tmp_path)
    assert '"time": "<time>"' in parts['last_run'] and '"reason_code"' in parts['collection_status']
    assert '111111111111' in parts['account_id'] and 'arn:aws:sns:' in parts['services.sns']
