"""Name an item by what it is. A path names an element of a list by its position, which changes when the order changes.

Only paths with such a position get a key. The key is a hash over the path in which every position is replaced by the element's
ARN or ID, or by its whole content. Elements with equal content have equal keys.
"""
import hashlib
import json

from ScoutSuite.output.result_encoder import ScoutJsonEncoder


KEY_VERSION = 'k1:'


def element_name(element):
    if isinstance(element, dict):
        for field in ('arn', 'id'):
            if isinstance(element.get(field), str) and element[field]:
                return element[field]
    # Twice, because only text keys sort alike in memory and in a saved report.
    plain = json.loads(json.dumps(element, cls=ScoutJsonEncoder))
    return json.dumps(plain, sort_keys=True, separators=(',', ':'))


def _child(node, parts):
    """(number of parts used, child, whether the part is a position). A key may contain dots: the shortest match wins."""
    if isinstance(node, list) and parts[0].isdecimal() and int(parts[0]) < len(node):
        return 1, node[int(parts[0])], True
    if isinstance(node, dict):
        for end in range(1, len(parts) + 1):
            key = '.'.join(parts[:end])
            if key in node:
                return end, node[key], False
            if end == 1 and key.isdecimal() and int(key) in node:  # In memory, some collectors use numbers as keys.
                return end, node[int(key)], False
    return None


def steps(services, path):
    """Yield (path so far, object, whether it is an element of a list) along a path, as far as the path exists."""
    parts, node, start = path.split('.'), services, 0
    while start < len(parts):
        child = _child(node, parts[start:])
        if child is None:
            return
        used, node, listed = child
        start += used
        yield '.'.join(parts[:start]), node, listed


def item_key(services, path):
    """The key of a path with a position in a list, or an empty string."""
    names, previous, positional = [], '', False
    for prefix, node, listed in steps(services, path):
        names.append(['element', element_name(node)] if listed else ['key', prefix[len(previous):].lstrip('.')])
        previous, positional = prefix, positional or listed
    if not positional:
        return ''
    names.append(['rest', path[len(previous):].lstrip('.')])
    return KEY_VERSION + hashlib.sha256(json.dumps(names).encode('utf-8')).hexdigest()[:32]


def counterpart(services, other, path):
    """The path of the same item in another report. Without the same element, the path of the list that would hold it."""
    found, previous, node = '', '', other
    for prefix, element, listed in steps(services, path):
        part = prefix[len(previous):].lstrip('.')
        if listed and isinstance(node, list):
            names = [element_name(candidate) for candidate in node]
            if element_name(element) not in names:
                return found
            part = str(names.index(element_name(element)))
        child = _child(node, part.split('.'))
        found, previous, node = (found + '.' + part).lstrip('.'), prefix, child[1] if child else None
    return found + path[len(previous):]


def add_item_keys(finding, services):
    """Add `item_keys`, one for each item, to a finding whose items include elements of lists."""
    keys = [item_key(services, item) for item in finding.get('items') or []]
    if any(keys):
        finding['item_keys'] = keys
