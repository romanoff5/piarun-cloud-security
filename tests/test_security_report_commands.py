"""The commands of scout-report for Piarun Security Report. The guard of the tests refuses every connection."""
import json
from pathlib import Path
import sys

import pytest

from piarun.report import security_report
from piarun.report.security_report import NotSent, Refused, Unconfirmed, sending, tls
from piarun.report.security_report.receipt import Receipt
from ScoutSuite.report_tools import main
from tests.contract.security_report_data import EXAMPLE, finding, results, write_results


ORIGIN = 'https://sr.example.test:8443'


class Terminal:
    """Standard input of a person who types one answer."""

    def __init__(self, text, is_terminal=True):
        self.text, self.is_terminal = text, is_terminal

    def isatty(self):
        return self.is_terminal

    def readline(self, *_):
        text, self.text = self.text, ''
        return text


@pytest.fixture
def sent(monkeypatch):
    """What the sender was called with. TLS and the connection have their own test, tools/verify_security_report_tls.py."""
    calls = []
    monkeypatch.setattr(tls, 'client_context', lambda credentials: credentials)
    monkeypatch.setattr(sending, 'send', lambda *call: calls.append(call) or Receipt(2, 0, replayed=False))
    return calls


def send(*more, file=EXAMPLE):
    return main(['send-security-report', str(file), '--origin', ORIGIN, '--assessment-id', 'asm_synthetic',
                 '--client-cert', 'cert.pem', '--client-key', 'key-name.pem', *more])


def test_export_writes_a_file_and_shows_only_numbers(tmp_path, capsys):
    path = write_results(tmp_path, results({'rule-name': finding(['s3.buckets.b-1'])}))
    output = tmp_path / 'job-1' / 'out.json'
    output.parent.mkdir()
    assert main(['export-security-report', str(path), '--output', str(output)]) == 0
    shown = capsys.readouterr().out
    assert 'Findings: 1 (1 danger, 0 warning, 0 review)' in shown and 'Complete scan: yes' in shown
    lines = shown.splitlines()
    expected = f'Written: {output}'
    assert lines.count(expected) == 1
    remaining = '\n'.join(line for line in lines if line != expected)
    assert not any(detail in remaining for detail in ('111111111111', 'b-1', 'rule-name', 'Bucket is open'))
    assert json.loads(output.read_text(encoding='utf-8'))['findings'][0]['rule_id'] == 'rule-name'
    before = output.read_bytes()
    assert main(['export-security-report', str(path), '--output', str(output)]) == 2
    assert 'use --force' in capsys.readouterr().err and output.read_bytes() == before
    assert main(['export-security-report', str(path), '--output', str(output), '--force']) == 0
    assert output.read_bytes() != before, 'a new batch'


def test_export_says_what_is_wrong_and_writes_nothing(tmp_path, capsys):
    path = write_results(tmp_path, results({'rule': finding(['s3.buckets.b-1'], description='x' * 256)}))
    assert main(['export-security-report', str(path), '--output', str(tmp_path / 'out.json')]) == 2
    assert 'findings[0].title (rule): is longer than 255 characters' in capsys.readouterr().err
    assert main(['export-security-report', str(tmp_path / 'none.js'), '--output', str(tmp_path / 'out.json')]) == 2
    assert not (tmp_path / 'out.json').exists()


def test_export_needs_an_output_and_the_old_formats_stay(tmp_path, capsys):
    path = write_results(tmp_path, results({'rule': finding(['s3.buckets.b-1'])}))
    with pytest.raises(SystemExit):
        main(['export-security-report', str(path)])
    with pytest.raises(SystemExit):
        main(['export', str(path), '--format', 'security-report'])
    capsys.readouterr()
    assert main(['export', str(path)]) == 0
    assert json.loads(capsys.readouterr().out)['schema'] == 'scoutsuite-finding-row-v1'


def test_send_asks_first_and_sends_the_checked_bytes(sent, monkeypatch, capsys):
    monkeypatch.setattr(sys, 'stdin', Terminal('asm_synthetic\n'))
    assert send() == 0
    (submission, target, credentials), = sent
    assert submission.content == EXAMPLE.read_bytes() and (target.origin, target.assessment) == (ORIGIN, 'asm_synthetic')
    assert credentials.authority is None
    shown = capsys.readouterr().out
    for text in (f'Destination: {ORIGIN}', 'Assessment: asm_synthetic', 'Account: synthetic-account (aws)',
                 'Complete scan: NO, 1 gaps', 'Imported: 2 new drafts, 0 findings'):
        assert text in shown
    assert 'synthetic-resource' not in shown and 'key-name' not in shown


@pytest.mark.parametrize('terminal', [Terminal('yes\n'), Terminal('\n'), Terminal('', False), Terminal('')])
def test_without_the_right_answer_nothing_is_sent(sent, monkeypatch, terminal):
    monkeypatch.setattr(sys, 'stdin', terminal)
    assert send() == 2 and not sent


def test_automation_has_its_own_option_and_is_never_asked(sent, monkeypatch):
    monkeypatch.setattr(sys, 'stdin', Terminal('', False))
    assert send('--send-without-asking') == 0 and len(sent) == 1
    monkeypatch.setattr(sys, 'stdin', Terminal('password\n'))
    with pytest.raises(ValueError, match='nobody can be asked'):
        sent[0][2].ask()
    with pytest.raises(SystemExit):
        send('--send')


@pytest.mark.parametrize('error, code, text', [
    (NotSent('reason'), 2, 'Not sent. reason.'), (Refused('reason'), 3, 'nothing was imported. reason.'),
    (Unconfirmed('reason'), 4, 'It is unknown whether the file was imported. reason.')])
def test_exit_codes_tell_the_outcomes_apart(monkeypatch, capsys, error, code, text):
    def fail(*_):
        raise error

    monkeypatch.setattr(tls, 'client_context', lambda credentials: credentials)
    monkeypatch.setattr(sending, 'send', fail)
    assert send('--send-without-asking') == code
    assert text in capsys.readouterr().err


def test_a_wrong_file_or_destination_never_reaches_the_sender(sent, tmp_path):
    changed = tmp_path / 'changed.json'
    changed.write_bytes(EXAMPLE.read_bytes().replace(b'"complete": false', b'"complete": true'))
    results_file = write_results(tmp_path, results({}))
    for file in (changed, results_file, tmp_path / 'none.json', tmp_path):
        assert send('--send-without-asking', file=file) == 2
    for name, value in (('--origin', 'http://sr.example.test'), ('--assessment-id', '..')):
        assert send('--send-without-asking', name, value) == 2
    assert not sent


def test_only_the_sender_knows_how_to_open_a_connection():
    """The modules of the export import nothing that could, and none of those that send."""
    folder = Path(security_report.__file__).parent
    text = '\n'.join(path.read_text(encoding='utf-8') for path in sorted(folder.glob('*.py'))
                     if path.stem not in ('sending', 'connection', 'tls'))
    assert not any(f'import {name}' in text for name in ('socket', 'ssl', 'http.client', 'urllib.request'))
    assert not any(f'security_report.{name} import' in text for name in ('sending', 'connection', 'tls'))
