"""The approved, bounded read of the server version endpoint (P21)."""

from __future__ import annotations

from functools import partial
import re
from typing import TYPE_CHECKING

from piarun.model import Gap, GapStatus, Place, Setting
from piarun.providers.kubernetes.auth import SessionError
from piarun.providers.kubernetes.responses import InvalidDocument, decode_object, read_body

if TYPE_CHECKING:
    from piarun.providers.kubernetes.session import KubernetesSession


PATH = '/version'
VERSION_PATH = ('serverVersion',)
_VERSION = re.compile(r'v[0-9]+\.[0-9]+\.[0-9]+(?:[-+][0-9A-Za-z.+-]+)?')
_ACCESS = frozenset({'denied', 'unauthenticated'})
_VERSION_ERRORS = {
    'throttled': 'VersionThrottled', 'timed_out': 'VersionTimedOut', 'server_unavailable': 'VersionServerUnavailable',
    'connection_failed': 'VersionConnectionFailed', 'expired_credentials': 'VersionCredentialsExpired',
}


async def server_version(session: KubernetesSession, place: Place) -> Setting | Gap:
    try:
        body = await session.read(partial(read_body, path=PATH))
        value = decode_object(body).get('gitVersion') if body is not None else None
    except SessionError as error:
        if error.code in _ACCESS:
            return Gap(place, GapStatus.DENIED, 'VersionDenied', PATH)
        return Gap(place, GapStatus.FAILED, _VERSION_ERRORS.get(error.code, 'VersionReadFailed'), PATH)
    except InvalidDocument:
        value = None
    if not isinstance(value, str) or not _VERSION.fullmatch(value):
        return Gap(place, GapStatus.FAILED, 'InvalidServerVersion', PATH)
    return Setting(place, VERSION_PATH, value)
