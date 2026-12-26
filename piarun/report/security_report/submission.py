"""An integration file as exact bytes that are known to satisfy contract v1."""
from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path
from typing import Any

from piarun.contracts import Limits, SchemaError
from piarun.contracts.json_text import parse
from piarun.report.security_report.json_schema import check, schema_v1
from piarun.report.security_report.problems import ContractError
from piarun.report.security_report.semantics import check_semantics


LIMITS = Limits(size=25 * 1024 * 1024, depth=32)
BYTE_ORDER_MARK = b'\xef\xbb\xbf'


@dataclasses.dataclass(frozen=True, slots=True)
class Submission:
    """content is what is written, sent and hashed. The document is only for reading, for example for a summary."""

    content: bytes
    document: dict[str, Any]

    @property
    def batch_id(self) -> str:
        return self.document['batch_id']

    @property
    def digest(self) -> str:
        return hashlib.sha256(self.content).hexdigest()

    @property
    def scan(self) -> dict[str, Any]:
        return self.document['scan']

    @property
    def findings(self) -> list[dict[str, Any]]:
        return self.document['findings']


def from_bytes(content: bytes) -> Submission:
    """Raises ContractError for everything that the contract does not allow."""
    if len(content) > LIMITS.size:
        raise ContractError('file', f'is larger than {LIMITS.size} bytes')
    if content.startswith(BYTE_ORDER_MARK):
        raise ContractError('file', 'starts with a byte order mark')
    try:
        document = parse(content.decode('utf-8'), LIMITS, 'file')
    except UnicodeDecodeError:
        raise ContractError('file', 'is not UTF-8') from None
    except SchemaError as error:
        raise ContractError(error.field, error.problem) from None
    check(document, schema_v1(), '')
    check_semantics(document)
    return Submission(content, document)


def from_document(document: dict[str, Any]) -> Submission:
    try:
        content = json.dumps(document, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode('utf-8')
    except UnicodeEncodeError:
        raise ContractError('file', 'would have a character that UTF-8 does not know') from None
    return from_bytes(content + b'\n')


def from_file(path: Path) -> Submission:
    """The file is read once. What is checked is what can be sent, whatever happens to the file later."""
    if not path.is_file():
        raise ContractError('file', 'does not exist or is not a file')
    with path.open('rb') as file:
        return from_bytes(file.read(LIMITS.size + 1))
