"""The TLS side of a transfer: whom this client trusts, and how it proves who it is."""
from __future__ import annotations

from collections.abc import Callable
import dataclasses
import os
from pathlib import Path
import ssl
import stat

from piarun.report.security_report.problems import ContractError


@dataclasses.dataclass(frozen=True, slots=True)
class Credentials:
    """Files in PEM format. authority: the certificate authority of a private server, or None for those that the system trusts.

    ask: gives the password of an encrypted key. It is called only for such a key.
    """

    certificate: Path
    key: Path
    authority: Path | None
    ask: Callable[[], str]


def _check_key(key: Path) -> None:
    """On Windows the access list decides, and docs/security-report-integration.md says how to set it."""
    if not key.is_file():
        raise ContractError('client key', 'is not a file')
    if os.name == 'posix' and stat.S_IMODE(key.stat().st_mode) & 0o077:
        raise ContractError('client key', 'can be read by others. Set its mode to 0600')


def client_context(credentials: Credentials) -> ssl.SSLContext:
    """TLS 1.2 or later with checks of certificate chain and host name. There is no way to turn them off.

    It is not made with ssl.create_default_context(), which writes session keys to a file if the environment asks for it.
    """
    _check_key(credentials.key)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.verify_flags |= ssl.VERIFY_X509_STRICT
    try:
        if credentials.authority is None:
            context.load_default_certs(ssl.Purpose.SERVER_AUTH)
        else:
            context.load_verify_locations(cafile=credentials.authority)
    except (ssl.SSLError, OSError):
        raise ContractError('CA file', 'has no certificate that can be read') from None
    try:
        context.load_cert_chain(credentials.certificate, credentials.key, password=credentials.ask)
    except (ssl.SSLError, OSError):
        raise ContractError('client certificate', 'cannot be used with this key. Check both files and the password') from None
    return context
