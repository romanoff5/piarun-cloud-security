"""Where a file goes: an HTTPS origin and an assessment, both named by the person who sends."""
from __future__ import annotations

import dataclasses
import re
from urllib.parse import quote

from piarun.report.security_report.problems import ContractError


# Only a name or address and a port. So nothing can hide in a user part, a path, a query or characters that parsers remove.
ORIGIN = re.compile(r'https://(?P<host>[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?|\[[0-9A-Fa-f:.]{2,45}\])'
                    r'(?::(?P<port>[0-9]{1,5}))?/?')
PATH = '/api/integrations/cloud-security/v1/assessments/{}/imports/'
LONGEST_ID = 48


@dataclasses.dataclass(frozen=True, slots=True)
class Destination:
    host: str
    port: int
    assessment: str

    @property
    def origin(self) -> str:
        return f'https://{f"[{self.host}]" if ":" in self.host else self.host}:{self.port}'

    @property
    def path(self) -> str:
        return PATH.format(quote(self.assessment, safe=''))


def destination(origin: str, assessment: str) -> Destination:
    """Raises ContractError if one of the two is not exactly what the contract describes."""
    found = ORIGIN.fullmatch(origin)
    port = int(found['port'] or 443) if found else 0
    if not found or not 0 < port < 65536:
        raise ContractError('origin', 'is not https://HOST or https://HOST:PORT')
    if not 1 <= len(assessment) <= LONGEST_ID or not assessment.isprintable() or assessment in ('.', '..'):
        raise ContractError('assessment ID', f'is not 1 to {LONGEST_ID} printable characters')
    return Destination(found['host'].strip('[]'), port, assessment)
