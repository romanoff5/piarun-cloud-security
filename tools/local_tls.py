"""A disposable certificate authority and a scripted HTTPS server on the loopback interface: for verify_security_report_tls.py.

Every key is made for one run, lives in a temporary folder and is worth nothing. No address outside of this computer is used.
"""
import contextlib
import datetime
import socket
import ssl
import threading

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID


HOST = 'localhost'


class Authority:
    """Issues certificates into a folder."""

    def __init__(self, folder, name):
        self.folder, self.key, self.name = folder, ec.generate_private_key(ec.SECP256R1()), _name(name)
        self.file = folder / f'{name}.pem'
        usage = x509.KeyUsage(*(place in (5, 6) for place in range(9)))
        certificate = _builder(self.name, self.name, self.key.public_key(), self.key.public_key()) \
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True) \
            .add_extension(usage, critical=True).sign(self.key, hashes.SHA256())
        self.file.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))

    def issue(self, name, host=None, days=1, password=None):
        """(certificate file, key file). host: for a server. days: until it ends; negative for one that has ended."""
        key = ec.generate_private_key(ec.SECP256R1())
        purpose = ExtendedKeyUsageOID.SERVER_AUTH if host else ExtendedKeyUsageOID.CLIENT_AUTH
        builder = _builder(_name(name), self.name, key.public_key(), self.key.public_key(), days) \
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True) \
            .add_extension(x509.ExtendedKeyUsage([purpose]), critical=False)
        if host:
            builder = builder.add_extension(x509.SubjectAlternativeName([x509.DNSName(host)]), critical=False)
        files = self.folder / f'{name}.crt', self.folder / f'{name}.key'
        files[0].write_bytes(builder.sign(self.key, hashes.SHA256()).public_bytes(serialization.Encoding.PEM))
        protection = serialization.BestAvailableEncryption(password) if password else serialization.NoEncryption()
        files[1].touch(0o600)
        files[1].write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, protection))
        return files


def _name(text):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, text)])


def _builder(subject, issuer, key, issuer_key, days=1):
    now = datetime.datetime.now(datetime.timezone.utc)
    return x509.CertificateBuilder().subject_name(subject).issuer_name(issuer).public_key(key) \
        .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(days=5)) \
        .not_valid_after(now + datetime.timedelta(days=days)) \
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key), critical=False) \
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(issuer_key), critical=False)


def server_context(files, client_authority, newest=ssl.TLSVersion.TLSv1_3):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.maximum_version = newest
    context.load_cert_chain(*files)
    context.verify_mode = ssl.CERT_REQUIRED
    context.load_verify_locations(client_authority.file)
    return context


def _read_request(stream):
    """(first line, headers in lower case, body)"""
    data = b''
    while b'\r\n\r\n' not in data:
        data += stream.recv(65536) or _ended()
    head, _, body = data.partition(b'\r\n\r\n')
    first, *lines = head.decode('ascii').split('\r\n')
    headers = [tuple(part.strip() for part in line.split(':', 1)) for line in lines]
    length = int(dict((name.lower(), value) for name, value in headers)['content-length'])
    while len(body) < length:
        body += stream.recv(65536) or _ended()
    return first, sorted((name.lower(), value) for name, value in headers), body


def _ended():
    raise ConnectionError


class Server:
    """Answers each connection with script(stream, request). connections counts all of them, requests only what was read."""

    def __init__(self, context, script, reads=True):
        self.context, self.script, self.reads = context, script, reads
        self.connections, self.requests, self.stopped = 0, [], threading.Event()
        family, *_, address = socket.getaddrinfo(HOST, 0, type=socket.SOCK_STREAM)[0]  # The one that a client tries first.
        assert address[0] in ('127.0.0.1', '::1')
        self.socket = socket.create_server(address[:2], family=family)
        self.origin = f'https://{HOST}:{self.socket.getsockname()[1]}'

    def _serve(self):
        while True:
            try:
                plain, _ = self.socket.accept()
            except OSError:
                return
            self.connections += 1
            with contextlib.suppress(OSError, ConnectionError), plain:
                plain.settimeout(10)
                with self.context.wrap_socket(plain, server_side=True) if self.context else plain as stream:
                    if self.reads:
                        self.requests.append(_read_request(stream))
                    self.script(stream, self)

    def __enter__(self):
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.stopped.set()
        with contextlib.suppress(OSError):
            self.socket.shutdown(socket.SHUT_RDWR)
        self.socket.close()
        self.thread.join(timeout=10)


def answer(status, body, content_type='application/json', **headers):
    """A script that sends one answer."""
    lines = [f'HTTP/1.1 {status} X', f'Content-Type: {content_type}', f'Content-Length: {len(body)}', 'Connection: close']
    lines += [f'{name}: {value}' for name, value in headers.items()]
    return lambda stream, _: stream.sendall('\r\n'.join(lines).encode() + b'\r\n\r\n' + body)
