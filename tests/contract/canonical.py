"""Reduce a saved report to records that mean the same in every implementation.

Reads the published results format only. Resources, findings, items and gaps are described by content: a position in a
list, the order of keys, times and formatting have no meaning.
"""
import collections
import json


NOT_INVENTORY = {'findings', 'filters'}


def load(path):
    """Read a results file: one line with the variable name, then JSON."""
    head, _, body = path.read_text(encoding='utf-8').partition('\n')
    if not head.strip().endswith('='):
        raise ValueError('The first line of a results file names its variable')
    return json.loads(body)


def content_key(value):
    """A stable name for a list element, made from what it contains."""
    if isinstance(value, (dict, list)):
        return json.dumps(value, sort_keys=True, separators=(',', ':'))
    return str(value)


def step(node, part):
    """(child, name) for one part of an item path. A list element is named by its content."""
    if isinstance(node, dict):
        key = part if part in node else next((key for key in node if str(key) == part), None)
        return (None if key is None else node[key]), part
    if isinstance(node, list) and part.isdigit() and int(part) < len(node):
        element = node[int(part)]
        return element, '[' + content_key(element) + ']'
    return None, part


def label(node, keys=('arn', 'name', 'id')):
    """What identifies an object for a reader, or nothing."""
    if not isinstance(node, dict):
        return None
    return next((node[key] for key in keys if isinstance(node.get(key), str) and node[key]), None)


def describe(services, path):
    """(resource, detail) of an item path: the closest named object, and the rest of the path without list positions."""
    node, parts, resource, start = services, [], '', 0
    for part in path.split('.'):
        node, name = step(node, part)
        parts.append(name)
        found = label(node) if len(parts) > 2 else None
        if found:
            resource, start = found, len(parts)
    return resource or path, '.'.join(parts[start:])


def region_of(parts):
    return parts[2] if len(parts) > 2 and parts[1] == 'regions' else 'global'


def inventory(node, path):
    """Every named object below a service: (service, type, region, name)."""
    if isinstance(node, list):
        children = [('[]', child) for child in node]
    elif isinstance(node, dict):
        children = [(str(key), child) for key, child in node.items() if len(path) > 1 or key not in NOT_INVENTORY]
        found = label(node, ('arn', 'id', 'name')) if len(path) > 2 else None
        if found:
            yield path[0], path[-2], region_of(path), found
    else:
        return
    for key, child in children:
        yield from inventory(child, path + [key])


def status_of(finding):
    """flagged, incomplete, not_applicable or passed. A finding that is flagged and incomplete is flagged."""
    if finding.get('flagged_items'):
        return 'flagged'
    status = finding.get('assessment_status')
    if status in ('incomplete', 'not_applicable'):
        return status
    return 'passed' if finding.get('checked_items') else 'not_applicable'


def findings_of(results):
    """(service, rule, finding) of a report."""
    for service, data in results['services'].items():
        for rule, finding in ((data or {}).get('findings') or {}).items():
            yield service, rule, finding


def gaps_of(results):
    issues = (results.get('collection_status') or {}).get('issues') or []
    return collections.Counter(
        (issue.get('scope'), issue.get('region') or 'all', issue.get('status'), issue.get('reason_code')) for issue in issues)


def canonical(results):
    """Records of a results file: {kind: {record key: value}}."""
    services, account = results['services'], str(results.get('account_id') or '')
    records = {'resource': collections.Counter(), 'finding': {}, 'item': collections.Counter(), 'gap': gaps_of(results)}
    for service, data in services.items():
        records['resource'].update((account, *row) for row in inventory(data, [service]))
    for service, rule, finding in findings_of(results):
        records['finding'][service, rule] = (finding.get('level'), status_of(finding), finding.get('checked_items', 0))
        for path in finding.get('items') or []:
            records['item'][(service, rule, region_of(path.split('.')), *describe(services, path))] += 1
    return records
