"""Signing in to AWS: which credentials are used, and whether AWS accepts them."""
import dataclasses
import logging
import re

import boto3

from piarun.providers.aws.identity import get_caller_identity

HIDDEN = '***'
LIBRARIES = ('botocore', 'botocore.auth', 'urllib3')
# Places where an error of AWS or of the HTTP library can quote credentials, also those of a profile that we never see.
_QUOTED = re.compile(r"""(Credential=|Signature=|x-amz-security-token:|Invalid header value )(b?'[^']*'|b?"[^"]*"|\S+)""",
                     re.IGNORECASE)


@dataclasses.dataclass(frozen=True)
class Product:
    """Who asks, for the logs of AWS."""

    name: str
    version: str
    details: str


class SignInError(Exception):
    """An error of signing in whose text contained credentials. This one does not."""


class IncompleteKeyError(Exception):
    """Only a part of an access key was given. The text names the missing part and no given value."""


def _source(profile: str | None, key_id: str | None, secret: str | None, token: str | None) -> dict[str, str]:
    """Arguments of the session for the first source that has a value. None of them: the default chain of the SDK."""
    if profile:
        return {'profile_name': profile}
    if not (key_id or secret or token):
        return {}
    missing = [name for name, value in (('access key ID', key_id), ('secret access key', secret)) if not value]
    if missing:  # With the default chain instead, another account than the intended one could be scanned.
        raise IncompleteKeyError(f'Missing: {" and ".join(missing)}. The default credentials are not used instead')
    return {'aws_access_key_id': key_id, 'aws_secret_access_key': secret, **({'aws_session_token': token} if token else {})}


def _without_credentials(text: str, credentials: tuple[str | None, ...]) -> str:
    # An error can quote a value with its line breaks escaped, so each part between spaces is looked for.
    parts = {part for value in credentials if value for part in value.split()}
    for part in sorted(parts, key=len, reverse=True):
        text = text.replace(part, HIDDEN)
    return _QUOTED.sub(rf'\g<1>{HIDDEN}', text)


def _accepted_session(product: Product, source: dict[str, str]) -> boto3.Session:
    session = boto3.Session(**source)
    # boto3 has no public way to change these for an existing session.
    inner = session._session
    inner.user_agent_name, inner.user_agent_version, inner.user_agent_extra = product.name, product.version, product.details
    get_caller_identity(session)
    return session


def signed_in_session(product: Product, profile: str | None = None, aws_access_key_id: str | None = None,
                      aws_secret_access_key: str | None = None, aws_session_token: str | None = None) -> boto3.Session:
    """A session that AWS has accepted, asked once. Raises the error of the step that failed, without any credentials in it."""
    for name in LIBRARIES:  # Their detailed messages contain signed requests.
        logging.getLogger(name).setLevel(logging.ERROR)
    source = _source(profile, aws_access_key_id, aws_secret_access_key, aws_session_token)
    try:
        return _accepted_session(product, source)
    except Exception as error:
        text = str(error)
        safe = _without_credentials(text, (aws_access_key_id, aws_secret_access_key, aws_session_token))
        if safe == text:
            raise
    raise SignInError(safe)  # Outside of the handler, or it would keep the first error with its text.
