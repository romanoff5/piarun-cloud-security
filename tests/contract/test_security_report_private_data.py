"""Secrets do not reach the file, identifiers are never changed, and only the owner can read what is written."""
import json
import os
from pathlib import Path
import stat
import time

import pytest

from piarun.contracts import read_javascript, write_sqlite
from piarun.report.security_report import ContractError, export, private_file
from piarun.report.security_report.private_file import write_private
from piarun.report.security_report.sensitive import REDACTED, has_secret, is_plain_address, redact, redact_values
from tests.contract.security_report_data import bucket, evidence, finding, observed, results, write_results


RULES = Path(__file__).parents[2] / 'ScoutSuite/providers'
B1 = 's3.buckets.b-1'
KEY_ID = 'AKIA' + 'SYNTHETIC0000000'
SECRETS = {
    'key': '-----BEGIN RSA PRIVATE KEY-----\nc3ludGhldGlj\n-----END RSA PRIVATE KEY-----',
    'cut key': '-----BEGIN PRIVATE KEY-----\nc3lu',
    'key ID': KEY_ID, 'JWT': 'eyJhbGciOiJub25l.eyJzdWIiOiJ4In0x.c2ln',
    'bearer': 'Bearer abcdefghijklmnop1234',
    'signed': 'https://b.example/o?X-Amz-Signature=0123456789abcdef', 'SAS': 'https://b.example/o?sv=1&sig=abcd%3D',
    'user': 'https://user:hunter22@b.example/', 'assignment': 'DB_PASSWORD=hunter22',
    'connection': 'AccountKey=c3ludGhldGlj==',
    'JSON': '{"client_secret": "hunter22"}', 'nested JSON': '"{\\"token\\": \\"hunter22\\"}"',
    'GitHub': 'ghp_0123456789abcdef'}


@pytest.mark.parametrize('name', SECRETS)
def test_secrets_are_recognized_and_replaced(name):
    text = f'before {SECRETS[name]} after'
    assert has_secret(text)
    clean = redact(text)
    assert REDACTED in clean and clean.startswith('before ') and not has_secret(clean)
    assert not any(part in clean for part in ('hunter22', 'c3lu', KEY_ID, '0123456789abcdef', 'abcd%3D'))


@pytest.mark.parametrize('unit', ['eyJaaaaaaaaaa-', '://a:', '-----BEGIN A ', 'token\\', 'bearer ', 'secret=', 'token"'])
def test_hostile_text_does_not_take_long(unit):
    """Half a million characters. With a square of the length it would take minutes."""
    started = time.monotonic()
    has_secret(unit * (500_000 // len(unit)))
    assert time.monotonic() - started < 10


def test_names_decide_about_values_without_a_form():
    values = {'db_password': 'plain', 'password_last_used': '2026-01-01', 'user_data_secret_status': 'detected',
              'MinimumPasswordLength': 6, 'nested': {'apiKey': ['a', 'b'], 'name': 'n'}, 'secret': None, 'has_token': True}
    assert redact_values(values) == {
        **values, 'db_password': REDACTED, 'nested': {'apiKey': [REDACTED, REDACTED], 'name': 'n'}}


def test_no_text_or_reference_of_a_shipped_rule_is_changed():
    files = sorted(RULES.glob('*/rules/findings/*.json'))
    assert len(files) > 700
    for file in files:
        rule = json.loads(file.read_text(encoding='utf-8'))
        for name in ('description', 'rationale', 'remediation'):
            assert redact(rule.get(name) or '') == (rule.get(name) or ''), (file.name, name)
        assert all(map(is_plain_address, rule.get('references') or ())), file.name


def test_evidence_is_redacted_and_the_rest_of_it_stays(tmp_path):
    data = finding([f'{B1}.api_key'], **evidence(observed(B1, api_key='hunter22', note=f'key {KEY_ID}', state='on')),
                   rationale=f'See {SECRETS["signed"]} here.')
    path = write_results(tmp_path, results({'rule': data}, buckets={'b-1': bucket('b-1', api_key='hunter22')}))
    row, = export(path, tmp_path / 'out.json').submission.findings
    assert row['resources'][0]['observed'].split('\n')[2:] == [
        'Flagged: api_key (value: "[redacted]")',
        'Evidence (policy-v1): {"api_key": "[redacted]", "note": "key [redacted]", "state": "on"}']
    assert row['description'] == 'See https://b.example/o?X-Amz-[redacted] here.'
    assert 'hunter22' not in (tmp_path / 'out.json').read_text(encoding='utf-8')


def test_an_identifier_with_a_secret_fails_the_export(tmp_path):
    """Another identifier would be made up, so there is no file."""
    path = write_results(tmp_path, results({'rule': finding([B1])}, buckets={'b-1': {'arn': SECRETS['signed']}}))
    with pytest.raises(ContractError, match=r'resource_id \(rule\): looks like a secret') as error:
        export(path, tmp_path / 'out.json')
    assert '0123456789abcdef' not in str(error.value) and os.listdir(tmp_path) == ['results.js']


def test_the_same_scan_gives_the_same_identities_and_another_batch(tmp_path):
    payload = results({'rule': finding([B1])})
    first, second = (export(write_results(tmp_path, payload), tmp_path / f'{name}.json').submission for name in 'ab')
    assert first.batch_id != second.batch_id
    assert {**first.document, 'batch_id': ''} == {**second.document, 'batch_id': ''}
    assert (tmp_path / 'a.json').read_bytes() == first.content
    other = export(write_results(tmp_path, {**payload, 'account_id': '222222222222'}), tmp_path / 'c.json').submission
    assert other.findings[0]['external_id'] != first.findings[0]['external_id']


def test_a_database_gives_the_same_findings(tmp_path):
    text = write_results(tmp_path, results({'rule': finding([B1])}))
    saved = read_javascript(text)
    write_sqlite(tmp_path / 'results.db', saved.results, saved.carried)
    one, two = (export(tmp_path / name, tmp_path / f'{name}.json').submission for name in ('results.js', 'results.db'))
    assert one.findings == two.findings and one.scan['scan_id'] != two.scan['scan_id']
    (tmp_path / 'broken.db').write_bytes(b'SQLite format 3\0' + b'x' * 5000)
    with pytest.raises(ValueError, match='not a readable SQLite database'):
        export(tmp_path / 'broken.db', tmp_path / 'never.json')


# --- The file ---

def test_an_existing_file_needs_permission_and_survives_an_error(tmp_path, monkeypatch):
    path = tmp_path / 'out.json'
    write_private(path, b'first')
    with pytest.raises(FileExistsError):
        write_private(path, b'second')
    monkeypatch.setattr(private_file, '_check_target', lambda *_: None)  # Somebody else created it in the meantime.
    with pytest.raises(FileExistsError):
        write_private(path, b'second')
    assert path.read_bytes() == b'first'
    monkeypatch.setattr(os, 'replace', lambda *_: (_ for _ in ()).throw(OSError('disk')))
    with pytest.raises(OSError, match='disk'):
        write_private(path, b'second', replace=True)
    assert path.read_bytes() == b'first' and os.listdir(tmp_path) == ['out.json']
    monkeypatch.undo()
    write_private(path, b'second', replace=True)
    assert path.read_bytes() == b'second' and os.listdir(tmp_path) == ['out.json']


def test_a_link_is_never_followed_or_replaced(tmp_path, monkeypatch):
    """Windows makes links only for administrators, so the answer of the system is replaced."""
    path, real = tmp_path / 'out.json', os.lstat
    path.write_bytes(b'first')
    link = os.stat_result((stat.S_IFLNK | 0o777, *real(path)[1:]))
    monkeypatch.setattr(os, 'lstat', lambda name, **more: link if Path(name) == path else real(name, **more))
    for replace in (False, True):
        with pytest.raises(ContractError, match='is a link or a folder'):
            write_private(path, b'second', replace)
    assert path.read_bytes() == b'first'


def test_the_results_file_is_never_the_output(tmp_path):
    path = write_results(tmp_path, results({}))
    before = path.read_bytes()
    with pytest.raises(ContractError, match='is the results file itself'):
        export(path, path, replace=True)
    with pytest.raises(ContractError, match='is a link or a folder'):
        export(path, tmp_path, replace=True)
    assert path.read_bytes() == before


def test_only_the_owner_can_read_the_file(tmp_path):
    path = tmp_path / 'out.json'
    write_private(path, b'x')
    if os.name == 'posix':
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
    else:
        assert set(windows_access(path)) <= {'SY', 'BA', 'OW'}, 'system, administrators, owner'


def windows_access(path):
    """Who is in the access list of a file, in the notation of Windows."""
    import ctypes
    import re
    advapi, kernel = ctypes.WinDLL('advapi32'), ctypes.WinDLL('kernel32')
    descriptor, text = ctypes.c_void_p(), ctypes.c_wchar_p()
    access_list = 4
    assert advapi.GetNamedSecurityInfoW(str(path), 1, access_list, None, None, None, None, ctypes.byref(descriptor)) == 0
    assert advapi.ConvertSecurityDescriptorToStringSecurityDescriptorW(descriptor, 1, access_list, ctypes.byref(text), None)
    found = re.findall(r'\(A;[^;]*;[^;]*;;;([^)]+)\)', text.value)
    kernel.LocalFree(descriptor)
    assert found
    return found
