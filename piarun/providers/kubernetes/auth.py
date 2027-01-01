"""Explicit Kubernetes target and credential inputs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import ipaddress
import re
from urllib.parse import urlsplit


_MESSAGES = {
    'invalid_target': 'Supply a cluster ID, explicit context and HTTPS server origin.',
    'cluster_mismatch': 'The selected kubeconfig server differs from the approved cluster origin.',
    'invalid_kubeconfig': 'Supply one valid, self-contained v1 kubeconfig.',
    'unknown_context': 'The explicit kubeconfig context is absent.',
    'ambiguous_context': 'A kubeconfig context, cluster or user name is duplicated.',
    'invalid_reference': 'The selected context must name a defined cluster and user.',
    'unsupported_kubeconfig': 'Use inline trust and an HTTPS origin without proxy or hostname overrides.',
    'unsupported_authentication': 'Use an inline token or client certificate without a plugin or file reference.',
    'invalid_credentials': 'Supply exactly one valid bearer token or unencrypted client certificate and key pair.',
    'expired_credentials': 'Supply new credentials before their declared expiration.',
    'invalid_tls_configuration': 'Check the explicit CA bundle and, if used, the client certificate and key.',
    'unsafe_tls_environment': 'Disable TLS session key logging before opening the client.',
    'invalid_limits': 'Supply a positive integer request limit and a finite positive timeout.',
    'sdk_unavailable': 'Install the locally approved Kubernetes SDK 37.0.3 environment.',
    'client_start_failed': 'The Kubernetes client could not be opened.',
    'request_outside_session': 'The request must be a read at the approved HTTPS origin.',
    'operation_not_allowed': 'The Kubernetes operation is outside the approved read-only scope.',
    'credential_override': 'The request attempted to override the session credentials.',
    'redirect_refused': 'The Kubernetes endpoint redirected the request. Verify the approved server origin.',
    'unauthenticated': 'The Kubernetes API rejected the credential. Check its validity, expiry and scope.',
    'denied': 'The Kubernetes API denied the selected identity access.',
    'not_found': 'The Kubernetes API endpoint or object is unavailable.',
    'gone': 'The Kubernetes API no longer serves the requested representation.',
    'throttled': 'The Kubernetes API rate limited the request.',
    'tls_failed': 'TLS authentication failed. Verify the endpoint hostname, trust and certificate validity.',
    'timed_out': 'The Kubernetes request exceeded its time limit.',
    'server_unavailable': 'The Kubernetes API returned a temporary server failure.',
    'connection_failed': 'The Kubernetes request could not maintain a connection to the approved endpoint.',
    'invalid_response': 'The Kubernetes API returned a list that cannot be interpreted.',
    'response_too_large': 'The Kubernetes API returned a list above the size limit.',
    'request_failed': 'The Kubernetes request failed.',
    'session_closed': 'The Kubernetes session is closed.',
    'client_close_failed': 'The Kubernetes client could not be closed.',
}
_LABEL = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?')
_BEARER = re.compile(r'[A-Za-z0-9._~+/-]+=*')
_PRIVATE_KEY = re.compile(
    rb'\s*-----BEGIN ((?:RSA |EC )?PRIVATE KEY)-----\r?\n[A-Za-z0-9+/=\r\n]+-----END \1-----\s*'
)


class SessionError(RuntimeError):
    """Fixed diagnostic for callers. No supplied or remote values enter the message."""

    def __init__(self, code: str, *, retry_after: int | None = None):
        self.code = code
        self.retry_after = retry_after if type(retry_after) is int and retry_after >= 0 else None
        super().__init__(_MESSAGES[code])


@dataclass(frozen=True, slots=True)
class ClusterTarget:
    """Operator-provided cluster account ID, configuration selection and expected HTTPS origin."""

    account_id: str
    context: str
    origin: str

    def __post_init__(self) -> None:
        if not _valid_name(self.account_id) or not _valid_name(self.context):
            raise SessionError('invalid_target')
        object.__setattr__(self, 'origin', https_origin(self.origin))


def _valid_name(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value.isprintable()


def https_origin(value: object) -> str:
    """Accept only HTTPS origins with a DNS name or IP and optional port."""
    if not isinstance(value, str) or not value.isascii() or re.search(r'[\x00-\x20\x7f\\@?#%]', value):
        raise SessionError('invalid_target')
    try:
        server = urlsplit(value)
        host, port = server.hostname, server.port
    except ValueError:
        host, port = None, None
    if host is None or server.scheme != 'https' or server.path not in ('', '/') or port == 0:
        raise SessionError('invalid_target')
    given = f'[{host}]' if ':' in host else host
    if server.netloc.lower() not in (given, f'{given}:{port}'):
        raise SessionError('invalid_target')
    authority = _authority(host)
    return f'https://{authority}' if port in (None, 443) else f'https://{authority}:{port}'


def _authority(host: str) -> str:
    if ':' in host:
        try:
            return f'[{ipaddress.IPv6Address(host)}]'
        except ValueError:
            pass  # The error quotes the host. urlsplit also accepts brackets around other kinds of address.
        raise SessionError('invalid_target')
    if len(host) > 253 or not all(_LABEL.fullmatch(label) for label in host.split('.')):
        raise SessionError('invalid_target')
    return host


class Credentials:
    """Explicit scoped token or client key pair and CA. Callers own the input material."""

    __slots__ = ('ca_pem', 'token', 'client_cert', 'client_key', 'expires_at')

    def __init__(self, ca_pem: str, *, token: str | None = None, client_cert: bytes | None = None,
                 client_key: bytes | None = None, expires_at: datetime | None = None):
        self.ca_pem = ca_pem
        self.token = token
        self.client_cert = client_cert
        self.client_key = client_key
        self.expires_at = expires_at

    def validate(self) -> None:
        if not isinstance(self.ca_pem, str) or not self.ca_pem.lstrip().startswith('-----BEGIN CERTIFICATE-----'):
            raise SessionError('invalid_tls_configuration')
        if self.token is not None:
            if not isinstance(self.token, str) or not _BEARER.fullmatch(self.token):
                raise SessionError('invalid_credentials')
            if self.client_cert is not None or self.client_key is not None:
                raise SessionError('invalid_credentials')
        elif not _valid_key_pair(self.client_cert, self.client_key):
            raise SessionError('invalid_credentials')
        check_expiry(self.expires_at)


def _valid_key_pair(cert: object, key: object) -> bool:
    return (isinstance(cert, bytes) and cert.lstrip().startswith(b'-----BEGIN CERTIFICATE-----')
            and isinstance(key, bytes) and bool(_PRIVATE_KEY.fullmatch(key)))


def check_expiry(expires_at: datetime | None) -> None:
    if expires_at is None:
        return
    if not isinstance(expires_at, datetime) or expires_at.utcoffset() is None:
        raise SessionError('invalid_credentials')
    if expires_at <= datetime.now(timezone.utc):
        raise SessionError('expired_credentials')
