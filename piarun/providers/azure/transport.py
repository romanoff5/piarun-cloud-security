"""The injected, bounded HTTP transport contract for Azure operations."""

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True, slots=True)
class HttpRequest:
    method: str
    url: str = field(repr=False)
    authorization: str = field(repr=False)
    max_response_bytes: int
    follow_redirects: bool = field(default=False, init=False)
    trust_env: bool = field(default=False, init=False)

    @property
    def headers(self) -> dict[str, str]:
        return {'Accept': 'application/json', 'Authorization': self.authorization}


@dataclass(frozen=True, slots=True)
class HttpResponse:
    status: int
    body: bytes = field(default=b'', repr=False)
    retry_after: str | None = field(default=None, repr=False)


class ResponseTooLarge(Exception):
    """The bounded transport stopped reading before retaining an oversized response."""


class InvalidHttpResponse(Exception):
    """The transport received an unexpected response representation."""


class Transport(Protocol):
    async def send(self, request: HttpRequest) -> HttpResponse:
        """Use verified HTTPS, honor both disabled flags and bound the decoded bytes read.

        Send once, return the original status, and raise ResponseTooLarge on a body over the limit.
        Cancellation must finish request cleanup before returning control.
        """
        ...

    async def aclose(self) -> None:
        """Close all owned network resources."""
        ...