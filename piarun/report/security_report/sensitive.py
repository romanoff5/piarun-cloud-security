"""Secrets in texts: how they are recognized and replaced. No list of forms is complete, so evidence is also chosen by name."""
from __future__ import annotations

from collections.abc import Mapping
import re
from typing import Any
from urllib.parse import urlsplit


REDACTED = '[redacted]'
WORDS = r'(?:pass(?:word|wd|phrase)|pwd|secret|token|credentials?|private_?key|api[_-]?key|access[_-]?key|account[_-]?key|' \
        r'signature|connection_?string)'
SECRETS = re.compile('|'.join((
    r'-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?(?:-----END [A-Z0-9 ]*PRIVATE KEY-----|\Z)',
    r'(?-i:\b(?:AKIA|ASIA)[A-Z0-9]{16}\b)',                       # ID of an access key of AWS: one half of a credential
    r'(?-i:(?<![\w-])eyJ[\w-]{8,}\.[\w-]{8,}(?:\.[\w-]*)?)',      # JSON Web Token. One start for each word keeps it fast
    r'(?-i:\b(?:gh[oprsu]_|github_pat_|xox[abeoprs]-|[rs]k_live_|glpat-)[\w-]{10,})',
    r'(?-i:\bAIza[\w-]{35}|\bya29\.[\w.-]{10,})',                # API key and OAuth token of Google
    r'\bbearer\s+[\w.~+/-]{16,}=*',
    r'(?<=://)[^\s/@:]*:[^\s/@]+(?=@)',                           # user:password in an address
    r'(?:' + WORDS + r'|\bsig)"?\s*=\s*"?(?!true\b|false\b|null\b|\[redacted\])[^\s&;,"\']{4,}',
    WORDS + r'\\*"\s*:\s*\\*"(?!\[redacted\])[^"]{4,}',
)), re.DOTALL | re.IGNORECASE)
SECRET_NAME = re.compile(WORDS, re.IGNORECASE)
# A name such as "secret_rotation_status" describes a secret and does not contain one.
DESCRIBES = re.compile(
    r'(?:status|state|enabled|required|active|policy|type|count|number|age|length|date|time|days|used|changed|rotated|'
    r'rotation|region|service|arns?|names?|ids?)$', re.IGNORECASE)


def has_secret(text: str) -> bool:
    return bool(SECRETS.search(text))


def redact(text: str) -> str:
    return SECRETS.sub(REDACTED, text)


def is_secret_name(name: str) -> bool:
    return bool(SECRET_NAME.search(name)) and not DESCRIBES.search(name)


def redact_values(value: Any, name: str = '') -> Any:
    """The same value without secrets. name: of the field that has it. Numbers and truth values are no secrets."""
    if isinstance(value, Mapping):
        return {redact(key): redact_values(item, key) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact_values(item, name) for item in value]
    if isinstance(value, str):
        return REDACTED if value and is_secret_name(name) else redact(value)
    return value


def is_plain_address(text: str) -> bool:
    """Whether a reference is an HTTPS address without a user, a password or a signature."""
    if not text.startswith('https://') or not text.isprintable() or ' ' in text or has_secret(text):
        return False
    try:
        address = urlsplit(text)
        return bool(address.hostname) and address.username is None and address.port != 0
    except ValueError:
        return False
