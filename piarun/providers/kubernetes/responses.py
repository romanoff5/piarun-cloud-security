"""Bounded SDK response reads and strict decoding of JSON objects."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from piarun.providers.kubernetes.request_retry import http_failure

if TYPE_CHECKING:
    from kubernetes.aio.client import ApiClient


_MAX_DOCUMENT_BYTES = 16 * 1024 * 1024
_CHUNK_BYTES = 64 * 1024


class InvalidDocument(ValueError):
    """The response is not a complete JSON object."""


async def read_body(client: ApiClient, *, path: str, accept: str = 'application/json',
                    limit: int = _MAX_DOCUMENT_BYTES) -> bytearray | None:
    """Read an approved response. None denotes a response above the byte limit."""
    wrapped = await client.call_api('GET', client.configuration.host + path, header_params={'Accept': accept})
    response = wrapped.response
    try:
        if response.status != 200:
            raise http_failure(response.status, getattr(response, 'headers', None))
        body = bytearray()
        async for chunk in response.content.iter_chunked(_CHUNK_BYTES):
            if len(body) + len(chunk) > limit:
                return None
            body.extend(chunk)
        return body
    finally:
        response.close()


def decode_object(body: bytearray) -> dict:
    try:
        value = json.loads(body, object_pairs_hook=_unique_fields, parse_constant=_invalid_constant)
    except (ValueError, RecursionError):
        value = None
    if not isinstance(value, dict):
        raise InvalidDocument
    return value


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise InvalidDocument
    return result


def _invalid_constant(_: str) -> None:
    raise InvalidDocument
