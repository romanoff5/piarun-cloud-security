"""Compatibility contract for the viewer's SQLite data requests."""
from collections.abc import Mapping
from itertools import islice
import json
import re
from urllib.parse import parse_qs

from piarun.contracts.sqlite import open_results


MAX_RESPONSE_BYTES = 8 * 1024 * 1024
PART_FRAME_BYTES = 1024  # Of an answer with entries, for everything around them.
MAX_PAGE_SIZE = 100
MAX_PAGE_INDEX = 100000
MAX_PATH_LENGTH = 2048
MAX_PATH_DEPTH = 32
MAX_START = 99999999
DATA_ROUTES = frozenset({'summary', 'data', 'full', 'page', 'part'})
PATH_SEGMENT_DENYLIST = frozenset({'.', '..', 'prototype', 'constructor'})
DECIMAL = re.compile(r'0|[1-9][0-9]{0,7}')


class ResponseError(Exception):
    """HTTP response with a fixed, non-sensitive message."""

    def __init__(self, status, message=''):
        super().__init__(message)
        self.status = status


def _integer(raw, lowest, highest):
    if raw is None or DECIMAL.fullmatch(raw) is None:
        raise ResponseError(400, 'Invalid numeric parameter')
    number = int(raw)
    if not lowest <= number <= highest:
        raise ResponseError(400, 'Numeric parameter outside allowed range')
    return number


def _segments(key):
    parts = key.split('¤')
    if len(key) > MAX_PATH_LENGTH or len(parts) > MAX_PATH_DEPTH or '\x00' in key or '\\x00' in key:
        raise ResponseError(400, 'Invalid result path')
    if any(not part or part.startswith('_') or part in PATH_SEGMENT_DENYLIST for part in parts):
        raise ResponseError(400, 'Invalid result path')
    return parts


def _select(value, path):
    try:
        for segment in _segments(path) if path else ():
            if isinstance(value, Mapping):
                value = value[segment]
            elif isinstance(value, list):
                value = value[_integer(segment, 0, MAX_START)]
            else:
                raise ResponseError(400, 'Cannot traverse a scalar')
    except (KeyError, IndexError):
        raise ResponseError(404, 'Result path does not exist') from None
    return value


def _metadata(value, page_preview=False):
    if isinstance(value, list):
        return {'type': 'list', 'length': len(value)}
    if not isinstance(value, Mapping):
        return value
    if page_preview:
        keys = list(islice(value, MAX_PAGE_SIZE + 1))
        if len(keys) > MAX_PAGE_SIZE:
            return {'type': 'dict', 'keys': keys[:-1], 'length': len(value), 'truncated': True}
    else:
        keys = list(value)
    return {'type': 'dict', 'keys': keys}


def _page(value, query):
    size = _integer(query.get('pagesize'), 1, MAX_PAGE_SIZE)
    start = _integer(query.get('page'), 0, MAX_PAGE_INDEX) * size
    if isinstance(value, Mapping):
        return {key: _metadata(value[key], page_preview=True) for key in sorted(value)[start:start + size]}
    if isinstance(value, list):
        return [_metadata(item, page_preview=True) for item in value[start:start + size]]
    raise ResponseError(400, 'Pagination requires a collection')


def _summary(results):
    fields = {key: results[key] for key in results if key != 'services'}
    services = results.get('services') or {}
    if not isinstance(services, dict) or any(not isinstance(service, dict) for service in services.values()):
        raise ResponseError(422, 'Invalid report services')
    fields['services'] = {name: {key: value for key, value in service.items()
                                if key in {'findings', 'filters'} or key.endswith('_count')}
                          for name, service in services.items()}
    return fields


def _parameters(route, text):
    allowed = {'page': {'key', 'page', 'pagesize'}, 'data': {'key'}, 'full': {'key'}, 'summary': set(),
               'part': {'key', 'start', 'of'}}
    try:
        pairs = parse_qs(text, keep_blank_values=True, max_num_fields=3, errors='strict')
    except ValueError:
        raise ResponseError(400, 'Invalid query parameters') from None
    if pairs.keys() - allowed[route] or any(len(values) != 1 for values in pairs.values()):
        raise ResponseError(400, 'Invalid query parameters')
    return {name: values[0] for name, values in pairs.items()}


def _encoded(value):
    encoder = json.JSONEncoder(ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    body = bytearray()
    try:
        for piece in encoder.iterencode({'data': value}):
            chunk = piece.encode('utf-8')
            if len(body) + len(chunk) > MAX_RESPONSE_BYTES:
                raise ResponseError(413, 'Report response exceeds size limit; use pagination')
            body.extend(chunk)
    except (TypeError, ValueError, RecursionError):
        raise ResponseError(422, 'Report value cannot be serialized') from None
    return body


def _entry(name, value):
    try:
        return json.dumps([name, value], ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode('utf-8')
    except (TypeError, ValueError, RecursionError):
        raise ResponseError(422, 'Report value cannot be serialized') from None


def _part(value, start):
    """The entries from a number on, as many as fit into one answer. "next" is the number of the first one that is missing, or null.

    An entry that is too large alone is only named, in "large". The viewer asks for its parts in the same way, so nothing is cut.
    """
    if isinstance(value, Mapping):
        entries = ((name, value[name]) for name in islice(value, start, None))
    elif isinstance(value, list):
        entries = enumerate(islice(value, start, None), start)
    else:
        raise ResponseError(413, 'A single value exceeds the size limit')
    found, size, more = [], PART_FRAME_BYTES, {'next': None}
    for number, (name, entry) in enumerate(entries, start):
        text = _entry(name, entry)
        if size + len(text) + 1 > MAX_RESPONSE_BYTES:
            alone = PART_FRAME_BYTES + len(text) + 1 > MAX_RESPONSE_BYTES
            more = {'next': number + 1, 'large': name} if alone else {'next': number}
            break
        found.append(text)
        size += len(text) + 1
    more['kind'] = 'object' if isinstance(value, Mapping) else 'list'
    return b'{"data":{"entries":[' + b','.join(found) + b'],' + bytes(_encoded(more))[len(b'{"data":{'):]


def _asked_part(results, query):
    if query.get('of') not in (None, 'summary'):
        raise ResponseError(400, 'Invalid query parameters')
    start = _integer(query.get('start'), 0, MAX_START)
    return _part(_select(_summary(results) if 'of' in query else results, query.get('key')), start)


def result_response(database, route, query_string, read=open_results):
    """Return bounded JSON for a recognized data route. read opens the report."""
    query = _parameters(route, query_string)
    path = query.get('key')
    if route == 'full' and not path:
        raise ResponseError(400, 'A bounded result key is required')
    with read(database) as results:
        if route == 'part':
            return _asked_part(results, query)
        if route == 'summary':
            return _encoded(_summary(results))
        value = _select(results, path)
        if route == 'page':
            value = _page(value, query)
        elif route == 'data':
            value = _metadata(value)
        return _encoded(value)
