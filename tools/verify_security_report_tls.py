"""Send integration files over real TLS to a server on this computer: certificates, answers, broken connections and retries.

Executed separately from guarded pytest, which rejects all sockets. Everything is synthetic and made for one run; no address
outside of the loopback interface is used, and no instance of Piarun Security Report.
"""
import json
import os
from pathlib import Path
import ssl
import sys
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from piarun.report.security_report import connection, from_bytes, from_file  # noqa: E402
from piarun.report.security_report import ContractError, NotSent, Refused, Unconfirmed  # noqa: E402
from piarun.report.security_report.destination import destination  # noqa: E402
from piarun.report.security_report.sending import send  # noqa: E402
from piarun.report.security_report.tls import Credentials, client_context  # noqa: E402
from ScoutSuite.report_tools import main as scout_report  # noqa: E402
from tools.local_tls import Authority, Server, answer, server_context  # noqa: E402


EXAMPLE = ROOT / '.scratch/cloud-report-integration/example-v1.json'
ASSESSMENT = 'asm_synthetic'
CODES = {400: 'invalid_request', 403: 'forbidden', 409: 'conflict', 413: 'too_large', 415: 'unsupported_media',
         422: 'invalid_payload', 429: 'rate_limited', 503: 'unavailable'}


def receipt(submission, **changes):
    number = len(submission.findings)
    return json.dumps({'contract_version': 1, 'batch_id': submission.batch_id, 'assessment_id': ASSESSMENT,
                       'sha256': submission.digest, 'created': number, 'existing': 0, 'received': number,
                       'scan_complete': submission.scan['complete'], **changes}).encode()


def expect(error, call, text=''):
    try:
        call()
    except error as found:
        assert text in str(found), f'{text!r} is not in {found}'
    else:
        raise AssertionError(f'{error.__name__} was expected')


class Checks:
    def __init__(self, folder):
        self.authority, self.stranger = Authority(folder, 'authority'), Authority(folder, 'stranger')
        self.server_files = self.authority.issue('server', 'localhost')
        self.client = self.authority.issue('client')
        self.sent = from_file(EXAMPLE)
        self.good = answer(201, receipt(self.sent))

    def server(self, script=None, files=None, **more):
        """A server that demands a client certificate of the authority."""
        return Server(server_context(files or self.server_files, self.authority, **more), script or self.good)

    def send(self, server, client=None, authority=None, submission=None, ask=str):
        files = client or self.client
        trusted = (authority or self.authority).file
        return send(submission or self.sent, destination(server.origin, ASSESSMENT),
                    client_context(Credentials(*files, trusted, ask)))

    def check_transfer_and_replay(self):
        """The same bytes and the same key each time, and none of the proxies that the environment names."""
        os.environ.update(HTTPS_PROXY='http://127.0.0.1:9', https_proxy='http://127.0.0.1:9', ALL_PROXY='http://127.0.0.1:9')
        for newest in (ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3):
            with self.server(newest=newest) as server:
                assert self.send(server).created == 2
                server.script = answer(200, receipt(self.sent))
                assert self.send(server).replayed
                first, second = server.requests
            assert first == second and first[2] == EXAMPLE.read_bytes()
            assert first[0] == f'POST /api/integrations/cloud-security/v1/assessments/{ASSESSMENT}/imports/ HTTP/1.1'
            host = server.origin.removeprefix('https://')
            assert first[1] == [
                ('accept', 'application/json'), ('connection', 'close'), ('content-length', str(len(first[2]))),
                ('content-type', 'application/json'), ('host', host), ('idempotency-key', self.sent.batch_id)]

    def check_servers_that_are_not_trusted(self):
        """The file never leaves: the server gets a connection and no request."""
        cases = [(self.stranger.issue('other', 'localhost'), None), (self.authority.issue('name', 'other.example'), None),
                 (self.authority.issue('old', 'localhost', days=-1), None), (self.server_files, self.stranger)]
        for files, authority in cases:
            with self.server(files=files) as server:
                expect(NotSent, lambda: self.send(server, authority=authority), 'certificate of the server is not accepted')
                assert server.connections == 1 and not server.requests
        with Server(None, self.good, reads=False) as server:
            expect(NotSent, lambda: self.send(server))
            assert not server.requests
        expect(NotSent, lambda: self.send(server), 'cannot be reached')

    def check_clients_that_are_not_accepted(self):
        """With TLS 1.3 the refusal comes after the request. If only the end of the connection arrives, the outcome is open."""
        clients = [self.stranger.issue('foreign'), self.authority.issue('expired', days=-1),
                   self.authority.issue('wrong', 'localhost')]
        for newest, errors in ((ssl.TLSVersion.TLSv1_2, NotSent), (ssl.TLSVersion.TLSv1_3, (NotSent, Unconfirmed))):
            for client in clients:
                with self.server(newest=newest) as server:
                    try:
                        self.send(server, client)
                    except errors:
                        assert not server.requests
                    else:
                        raise AssertionError('The server has accepted a wrong certificate')

    def check_encrypted_key(self):
        client = self.authority.issue('locked', password=b'synthetic')
        with self.server() as server:
            assert self.send(server, client, ask=lambda: 'synthetic').created == 2
            expect(ContractError, lambda: self.send(server, client, ask=lambda: 'wrong'), 'client certificate')
            expect(ContractError, lambda: self.send(server, (client[0], self.client[1])), 'client certificate')
            assert server.connections == 1

    def check_answers(self):
        with self.server() as server:
            for status, code in CODES.items():
                server.script = answer(status, json.dumps({'error': {'code': code, 'message': 'remote words'}}).encode())
                expect(Refused, lambda: self.send(server), code)
            other = self.sent.digest[::-1]
            for script in (answer(302, b'', Location=server.origin),
                           answer(307, receipt(self.sent), Location='http://127.0.0.1:9/'),
                           answer(201, receipt(self.sent), 'text/html'), answer(201, receipt(self.sent, sha256=other)),
                           answer(200, receipt(self.sent, created=1)), answer(201, b'x' * 200_000), answer(502, b'<html>')):
                server.script = script
                expect(Unconfirmed, lambda: self.send(server))
            assert server.connections == len(CODES) + 7, 'no redirect was followed and nothing was sent twice'

    def check_broken_connections(self):
        """A total time holds although the server sends a byte now and then."""
        def drip(stream, server):
            stream.sendall(b'HTTP/1.1 201 X\r\nA: ')
            while not server.stopped.wait(0.1):
                stream.sendall(b'x')

        steps = connection.FOR_A_STEP, connection.IN_ALL
        connection.FOR_A_STEP, connection.IN_ALL = 0.5, 1.5
        for script in (lambda *_: None, lambda stream, _: stream.sendall(b'HTTP/1.1 201 X\r\nContent-Length: 900\r\n\r\n{'),
                       lambda _, server: server.stopped.wait(3), drip):
            started = time.monotonic()
            with self.server(script) as server:
                expect(Unconfirmed, lambda: self.send(server))
                assert server.connections == 1 and time.monotonic() - started < 3
        connection.FOR_A_STEP, connection.IN_ALL = steps

    def check_interruption(self):
        """A person who stops the transfer does not know what the server has done."""
        def stop(*_):
            raise KeyboardInterrupt

        read, connection._Answer.readinto = connection._Answer.readinto, stop
        try:
            with self.server() as server:
                expect(Unconfirmed, lambda: self.send(server), 'interrupted')
        finally:
            connection._Answer.readinto = read

    def check_early_refusal(self):
        """The server refuses a large file before it has read it. That must never be a success, and must not wait for long."""
        large = from_bytes(EXAMPLE.read_bytes().ljust(20 * 1024 * 1024, b' '))
        script = answer(413, json.dumps({'error': {'code': 'too_large', 'message': ''}}).encode())
        with Server(server_context(self.server_files, self.authority), script, reads=False) as server:
            expect((Refused, Unconfirmed), lambda: self.send(server, submission=large))
        with self.server(answer(201, receipt(large))) as server:
            assert self.send(server, submission=large).created == 2 and server.requests[0][2] == large.content

    def check_command(self, folder):
        """The command sends what it was given. With a wrong file there is not even a connection."""
        wrong = folder / 'wrong.json'
        wrong.write_bytes(EXAMPLE.read_bytes().replace(b'"complete": false', b'"complete": true'))
        with self.server() as server:
            options = ['--origin', server.origin, '--assessment-id', ASSESSMENT, '--client-cert', str(self.client[0]),
                       '--client-key', str(self.client[1]), '--ca-file', str(self.authority.file), '--send-without-asking']
            assert scout_report(['send-security-report', str(wrong), *options]) == 2 and server.connections == 0
            assert scout_report(['send-security-report', str(EXAMPLE), *options]) == 0 and len(server.requests) == 1
            server.script = answer(403, b'{"error":{"code":"forbidden","message":""}}')
            assert scout_report(['send-security-report', str(EXAMPLE), *options]) == 3


def main():
    with tempfile.TemporaryDirectory(prefix='security-report-tls-') as name:
        checks = Checks(Path(name))
        checks.check_command(Path(name))
        found = [check for check in sorted(vars(Checks)) if check.startswith('check_') and check != 'check_command']
        for check in found:
            started = time.monotonic()
            getattr(checks, check)()
            print(f'{check}: passed in {time.monotonic() - started:.1f} s', flush=True)
    print(f'Security Report over TLS on the loopback interface: PASSED ({len(found) + 1} groups, {ssl.OPENSSL_VERSION})')


if __name__ == '__main__':
    main()
