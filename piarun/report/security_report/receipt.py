"""The answer of the receiver. Only a receipt that fits the sent bytes in every field is a success."""
from __future__ import annotations

import dataclasses
from email.message import Message
from typing import Any

from piarun.contracts import Limits, SchemaError
from piarun.contracts.json_text import parse
from piarun.report.security_report.problems import Refused, Unconfirmed
from piarun.report.security_report.submission import Submission


CREATED, REPLAYED = 201, 200
LIMITS = Limits(size=64 * 1024, depth=8)
REFUSALS = (400, 403, 409, 413, 415, 422, 429, 503)
MEANINGS = {
    'invalid_request': 'the request was malformed',
    'forbidden': 'this certificate may not import this account into this assessment, or there is no such assessment',
    'conflict': 'the assessment has another file with this batch ID, or it accepts no imports any more',
    'too_large': 'the file is too large',
    'unsupported_media': 'the media type is not accepted',
    'invalid_payload': 'the file does not satisfy the contract',
    'rate_limited': 'there were too many requests. Send the same file again later',
    'unavailable': 'the service is not available at the moment. Send the same file again later'}


@dataclasses.dataclass(frozen=True, slots=True)
class Receipt:
    """replayed: the receiver had this file already and answered with its first receipt."""

    created: int
    existing: int
    replayed: bool


def _is_json(headers: Message) -> bool:
    charset = headers.get_param('charset', 'utf-8')
    return headers.get_content_type() == 'application/json' and 'Content-Type' in headers \
        and isinstance(charset, str) and charset.lower() == 'utf-8' \
        and headers.get('Content-Encoding', 'identity').strip().lower() == 'identity'


def _document(headers: Message, content: bytes) -> Any:
    if not _is_json(headers) or len(content) > LIMITS.size:
        return None
    try:
        return parse(content.decode('utf-8'), LIMITS, 'answer')
    except (UnicodeDecodeError, SchemaError):
        return None


def _is_count(value: Any) -> bool:
    return type(value) is int and value >= 0


def _receipt(answer: Any, submission: Submission, assessment: str) -> tuple[int, int] | None:
    """(created, existing), or None if anything in it differs from what was sent."""
    received = len(submission.findings)
    expected = {'contract_version': 1, 'batch_id': submission.batch_id, 'assessment_id': assessment,
                'sha256': submission.digest, 'received': received, 'scan_complete': submission.scan['complete']}
    if not isinstance(answer, dict) or set(answer) != {*expected, 'created', 'existing'}:
        return None
    if any(type(answer[name]) is not type(value) or answer[name] != value for name, value in expected.items()):
        return None
    created, existing = answer['created'], answer['existing']
    return (created, existing) if _is_count(created) and _is_count(existing) and created + existing == received else None


def read_answer(status: int, headers: Message, content: bytes, submission: Submission, assessment: str) -> Receipt:
    """Raises Refused or Unconfirmed. What the receiver wrote is never repeated, because it could be anything."""
    answer = _document(headers, content)
    if status in (CREATED, REPLAYED):
        numbers = _receipt(answer, submission, assessment)
        if numbers is None:
            raise Unconfirmed(f'The answer has status {status}, but its receipt does not fit the file')
        return Receipt(*numbers, replayed=status == REPLAYED)
    if 300 <= status < 400:
        raise Unconfirmed(f'The server answered with a redirect (status {status}). It was not followed')
    error = answer.get('error') if isinstance(answer, dict) else None
    code = error.get('code') if isinstance(error, dict) else None
    if status not in REFUSALS or not isinstance(code, str) or code not in MEANINGS:
        raise Unconfirmed(f'The answer has status {status} and is not one that the contract describes')
    raise Refused(f'Status {status}, {code}: {MEANINGS[code]}')
