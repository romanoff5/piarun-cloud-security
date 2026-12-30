"""Opt-in schema 1 item evidence candidate for PCI-10A.14 integration tests."""

from collections import Counter
from dataclasses import replace

from piarun.contracts.checks import SchemaError, number, one_of, optional, required
from piarun.contracts.findings import read_finding, write_finding
from piarun.contracts.json_text import thaw
from piarun.contracts.paths import item_path, subject_path
from piarun.model import CheckedItem, Evidence, Outcome, Place, ResourceRef, Unlisted

if __package__:
    from .pci_10a_compact_candidate import FIELD as COMPACT_FIELD, PATH as COMPACT_PATH, decode_compact, encode_compact
else:
    from pci_10a_compact_candidate import FIELD as COMPACT_FIELD, PATH as COMPACT_PATH, decode_compact, encode_compact


FIELD = 'kspm_items_v1'
_PATH = f'evaluation_summary.{FIELD}'
_ITEM = {'subject': str, 'resource': bool, 'setting': str, 'key': str, 'outcome': str, 'excepted': bool}


def _encoded(item, excepted):
    row = {'subject': subject_path(item.resource), 'resource': isinstance(item.resource, ResourceRef),
           'setting': item.setting, 'key': item.key, 'outcome': item.outcome.value, 'excepted': excepted}
    if item.evidence is not None:
        row['evidence'] = {'source': item.evidence.source, 'values': thaw(item.evidence.values)}
    return row


def _legacy_items(finding):
    unknown_paths = Counter(item_path(item) for item in finding.with_outcome(Outcome.UNKNOWN))
    insecure = finding.flagged + finding.excepted
    insecure_paths = {path for item in insecure for path in (item_path(item), subject_path(item.resource))}
    reserved = set(unknown_paths) | insecure_paths
    return tuple(
        _unknown_alias(item, index, reserved)
        if item.outcome is Outcome.UNKNOWN and (unknown_paths[item_path(item)] > 1 or item_path(item) in insecure_paths)
        else item
        for index, item in enumerate(finding.items)
    )


def _compatibility_view(finding):
    view = write_finding(replace(finding, items=_legacy_items(finding)))
    summary = view.setdefault('evaluation_summary', {})
    # Older readers cannot use more than one object-level observation for flagged and excepted siblings.
    repeated = Counter(subject_path(item.resource) for item in finding.flagged + finding.excepted)
    if 'observations' in summary:
        summary['observations'] = [
            row for row in summary['observations']
            if row['outcome'] == Outcome.UNKNOWN.value or repeated[row['resource_path']] == 1
        ]
    return view


def _unknown_alias(item, index, reserved):
    prefix = f'{item.setting}.' if item.setting else ''
    alias = replace(item, setting=f'{prefix}$unknown-{index}')
    while item_path(alias) in reserved:
        alias = replace(alias, setting=f'{alias.setting}~')
    reserved.add(item_path(alias))
    return alias


def write_candidate_v1(finding):
    """Keep the original fields and add precise item rows only for KSPM findings."""
    if not finding.rule_id.startswith('KSPM-'):
        return write_finding(finding)
    view = _compatibility_view(finding)
    view['evaluation_summary'][FIELD] = {
        'items': [_encoded(item, False) for item in finding.items] + [_encoded(item, True) for item in finding.excepted],
        'unlisted': {'secure': finding.unlisted.secure, 'not_applicable': finding.unlisted.not_applicable},
    }
    return view


def _without_evidence(item):
    return item if item.evidence is None or item.outcome is Outcome.SECURE else replace(item, evidence=None)


def write_candidate(finding):
    """Keep the shared Schema 1 decisions and add lossless indexed item evidence for KSPM."""
    if not finding.rule_id.startswith('KSPM-'):
        return write_finding(finding)
    items = tuple(map(_without_evidence, _legacy_items(finding)))
    excepted = tuple(map(_without_evidence, finding.excepted))
    view = write_finding(replace(finding, items=items, excepted=excepted))
    counts = finding.numbers
    summary = view.setdefault('evaluation_summary', {})
    summary.pop('observations', None)
    summary['counts'] = {'insecure': counts.flagged + counts.excepted, 'unknown': counts.unknown,
                         'secure': counts.secure, 'not_applicable': counts.not_applicable}
    summary[COMPACT_FIELD] = encode_compact(finding)
    return view


def _subject(locator, service, name, resource, path):
    if resource:
        ref = locator.refs.get(name)
        if ref is None or ref.place.service != service:
            raise SchemaError(path, 'resource is absent or belongs to another service')
        return ref
    place, rest = locator.locate(service, name, path)
    if not isinstance(place, Place) or rest or subject_path(place) != name:
        raise SchemaError(path, 'invalid service or region subject')
    return place


def _decoded(locator, service, row):
    required(row, _ITEM, _PATH)
    outcome = one_of(row['outcome'], Outcome, f'{_PATH}.outcome')
    evidence = optional(row, 'evidence', dict, _PATH)
    if evidence is not None:
        required(evidence, {'source': str, 'values': dict}, f'{_PATH}.evidence')
        if not evidence['source']:
            raise SchemaError(_PATH, 'empty evidence source')
        evidence = Evidence(evidence['values'], evidence['source'])
    if (outcome is Outcome.SECURE and not (evidence and evidence.values)
            or row['excepted'] and outcome is not Outcome.INSECURE):
        raise SchemaError(_PATH, 'item outcome contradicts the evidence or exception state')
    subject = _subject(locator, service, row['subject'], row['resource'], _PATH)
    return CheckedItem(subject, outcome, evidence, row['setting'], row['key'])


def _checked_rows(base, detail, locator):
    required(detail, {'items': list, 'unlisted': dict}, _PATH)
    counted = required(detail['unlisted'], {'secure': int, 'not_applicable': int}, _PATH)
    unlisted = Unlisted(number(counted, 'secure', _PATH), number(counted, 'not_applicable', _PATH))
    items, excepted = [], []
    for row in detail['items']:
        item = _decoded(locator, base.service, row)
        (excepted if row['excepted'] else items).append(item)
    return _validate(base, (tuple(items), tuple(excepted), unlisted), _PATH)


def _validate(base, parts, path):
    items, excepted, unlisted = parts
    fixed = replace(base, items=items, excepted=excepted, unlisted=unlisted)
    identities = {(item.resource, item.setting, item.key) for item in items + excepted}
    if len(identities) != len(items) + len(excepted):
        raise SchemaError(path, 'duplicate item identity')
    if fixed.numbers != base.numbers:
        raise SchemaError(path, 'item outcomes disagree with the schema 1 counts')
    if _flagged_ids(fixed) != _flagged_ids(base) or _excepted_paths(fixed) != _excepted_paths(base):
        raise SchemaError(path, 'item identity disagrees with the schema 1 finding')
    if _unknown_paths(fixed) != {item_path(item) for item in base.with_outcome(Outcome.UNKNOWN)}:
        raise SchemaError(path, 'unknown item paths disagree with the schema 1 finding')
    return fixed


def _unknown_paths(finding):
    return {item_path(item) for item in _legacy_items(finding) if item.outcome is Outcome.UNKNOWN}


def _flagged_ids(finding):
    return Counter((item_path(item), item.key) for item in finding.flagged)


def _excepted_paths(finding):
    return Counter(item_path(item) for item in finding.excepted)


def _validate_summary(finding, summary):
    fields = ('insecure', 'unknown', 'secure', 'not_applicable')
    counts = required(summary.get('counts'), dict.fromkeys(fields, int), COMPACT_PATH)
    expected = finding.numbers
    observed = tuple(number(counts, field, COMPACT_PATH) for field in fields)
    if observed != (expected.flagged + expected.excepted, expected.unknown, expected.secure, expected.not_applicable):
        raise SchemaError(COMPACT_PATH, 'item outcomes disagree with the schema 1 summary counts')


def read_candidate(service, rule, data, locator, inventory):
    """Validate extension rows against the shared result before restoring individual evidence."""
    base = read_finding(service, rule, data, locator, inventory)
    if locator.account.provider != 'kubernetes' or not rule.startswith('KSPM-'):
        return base
    summary = optional(data, 'evaluation_summary', dict, rule) or {}
    if COMPACT_FIELD in summary:
        if FIELD in summary:
            raise SchemaError(COMPACT_PATH, 'conflicting report candidate versions')
        def locate(name, resource):
            return _subject(locator, service, name, resource, COMPACT_PATH)

        fixed = _validate(base, decode_compact(summary[COMPACT_FIELD], locate), COMPACT_PATH)
        _validate_summary(fixed, summary)
        return fixed
    if FIELD in summary:
        return _checked_rows(base, summary[FIELD], locator)
    counts = optional(summary, 'counts', dict, 'evaluation_summary') or {}
    if number(counts, 'unknown', 'evaluation_summary.counts') > base.numbers.unknown:
        raise SchemaError('evaluation_summary.counts', 'unrecoverable outcomes in older KSPM evidence')
    return base
