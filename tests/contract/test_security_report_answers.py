"""Where a file may go, and which answers count as a success. Only tools/verify_security_report_tls.py opens connections."""
from email.message import Message
import json
import os
import ssl

import pytest

from piarun.report.security_report import ContractError, Refused, Unconfirmed, from_file
from piarun.report.security_report.destination import destination
from piarun.report.security_report.receipt import Receipt, read_answer
from piarun.report.security_report.tls import Credentials, client_context
from tests.contract.security_report_data import EXAMPLE


SENT = from_file(EXAMPLE)
GOOD = {'contract_version': 1, 'batch_id': SENT.batch_id, 'assessment_id': 'asm_synthetic', 'sha256': SENT.digest,
        'created': 2, 'existing': 0, 'received': 2, 'scan_complete': False}


def answer(status, body, content_type='application/json', **headers):
    message = Message()
    if content_type:
        message['Content-Type'] = content_type
    for name, value in headers.items():
        message[name.replace('_', '-')] = value
    content = body if isinstance(body, bytes) else json.dumps(body).encode()
    return read_answer(status, message, content, SENT, 'asm_synthetic')


@pytest.mark.parametrize('origin, host, port, shown', [
    ('https://sr.example', 'sr.example', 443, 'https://sr.example:443'),
    ('https://sr.example:8443/', 'sr.example', 8443, 'https://sr.example:8443'),
    ('https://10.0.0.1', '10.0.0.1', 443, 'https://10.0.0.1:443'), ('https://[::1]:8443', '::1', 8443, 'https://[::1]:8443')])
def test_an_origin(origin, host, port, shown):
    found = destination(origin, 'asm_synthetic')
    assert (found.host, found.port) == (host, port) and shown == found.origin
    assert found.path == '/api/integrations/cloud-security/v1/assessments/asm_synthetic/imports/'


@pytest.mark.parametrize('origin', [
    '', 'sr.example', 'http://sr.example', 'HTTP://sr.example', 'https://', 'https://u:p@sr.example',
    'https://sr.example/path', 'https://sr.example?x=1', 'https://sr.example#x', 'https://sr.example:0',
    'https://sr.example:65536', 'https://sr.example\n',
    'https://sr.example\r\nHost: x', ' https://sr.example', 'https://sr.example\\@x', 'https://-', 'https://sr.example:'])
def test_what_is_no_origin(origin):
    with pytest.raises(ContractError, match='origin'):
        destination(origin, 'asm_synthetic')


def test_the_assessment_is_one_part_of_the_path():
    path = destination('https://a.example', 'a/../b?c#d%').path
    assert path.endswith('/assessments/a%2F..%2Fb%3Fc%23d%25/imports/')
    for name in ('', 'x' * 49, '.', '..', 'a\nb', 'a\0'):
        with pytest.raises(ContractError, match='assessment ID'):
            destination('https://a.example', name)


def test_receipts():
    assert answer(201, GOOD) == Receipt(2, 0, replayed=False)
    replayed = answer(200, {**GOOD, 'created': 0, 'existing': 2}, 'application/json; charset=UTF-8')
    assert replayed == Receipt(0, 2, replayed=True)


@pytest.mark.parametrize('change', [
    {'contract_version': 2}, {'contract_version': True}, {'batch_id': '22222222-2222-4222-8222-222222222222'},
    {'assessment_id': 'asm_other'}, {'sha256': '0' * 64}, {'sha256': SENT.digest.upper()}, {'created': 1},
    {'created': 3, 'existing': -1}, {'created': 2.0},
    {'received': 3, 'created': 3}, {'scan_complete': True}, {'scan_complete': 0},
    {'extra': 1}, {'created': None}])
def test_a_receipt_that_differs_is_no_success(change):
    with pytest.raises(Unconfirmed, match='receipt does not fit'):
        answer(201, {**GOOD, **change})


@pytest.mark.parametrize('body, content_type, headers', [
    (GOOD, 'text/html', {}), (GOOD, '', {}), (GOOD, 'application/json; charset=latin-1', {}), (b'', 'application/json', {}),
    (GOOD, 'application/json', {'Content_Encoding': 'gzip'}), (b'[]', 'application/json', {}),
    (json.dumps(GOOD).encode()[:-1] + b', "created": 2}', 'application/json', {}), (b' ' * 70000, 'application/json', {}),
    ({name: value for name, value in GOOD.items() if name != 'existing'}, 'application/json', {})],
    ids=lambda value: str(value)[:30])
def test_an_answer_that_is_no_receipt_is_no_success(body, content_type, headers):
    with pytest.raises(Unconfirmed):
        answer(201, body, content_type, **headers)


@pytest.mark.parametrize('status, code', [
    (400, 'invalid_request'), (403, 'forbidden'), (409, 'conflict'), (413, 'too_large'), (415, 'unsupported_media'),
    (422, 'invalid_payload'), (429, 'rate_limited'), (503, 'unavailable')])
def test_refusals_name_the_code_and_not_the_words_of_the_server(status, code):
    with pytest.raises(Refused, match=f'Status {status}, {code}') as error:
        answer(status, {'error': {'code': code, 'message': 'remote words'}})
    assert 'remote words' not in str(error.value)


@pytest.mark.parametrize('status, body', [
    (301, GOOD), (307, GOOD), (202, GOOD), (204, b''), (500, {'error': {'code': 'unavailable'}}), (502, b'<html>remote words'),
    (403, b'<html>remote words'), (422, {'error': {'code': 'remote words'}}), (422, {'error': 'remote words'}), (404, GOOD)])
def test_every_other_answer_leaves_the_outcome_open(status, body):
    with pytest.raises(Unconfirmed, match=str(status)) as error:
        answer(status, body)
    assert 'remote words' not in str(error.value)


def test_files_for_tls_are_checked_before_a_connection(tmp_path):
    key = tmp_path / 'client-key-name.pem'
    broken = tmp_path / 'broken.pem'
    for path in (key, broken):
        path.write_text('no key', encoding='utf-8')
        path.chmod(0o600)
    missing = tmp_path / 'no'
    for authority, certificate, message in ((broken, key, 'CA file'), (None, broken, 'client certificate'),
                                            (None, missing, 'client certificate')):
        with pytest.raises(ContractError, match=message) as error:
            client_context(Credentials(certificate, key, authority, str))
        assert 'client-key-name' not in str(error.value)
    with pytest.raises(ContractError, match='client key: is not a file'):
        client_context(Credentials(broken, missing, None, str))
    if os.name == 'posix':
        key.chmod(0o640)
        with pytest.raises(ContractError, match='can be read by others'):
            client_context(Credentials(broken, key, None, str))


def test_the_context_checks_the_server_and_writes_no_session_keys(tmp_path, monkeypatch):
    monkeypatch.setenv('SSLKEYLOGFILE', str(tmp_path / 'keys.txt'))
    monkeypatch.setattr(ssl.SSLContext, 'load_cert_chain', lambda *_, **__: None)
    key = tmp_path / 'key.pem'
    key.touch(0o600)
    context = client_context(Credentials(key, key, None, str))
    assert context.verify_mode is ssl.CERT_REQUIRED and context.check_hostname
    assert context.minimum_version is ssl.TLSVersion.TLSv1_2 and not context.keylog_filename
