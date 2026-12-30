"""Indexed subject and evidence tables for the isolated Kubernetes report candidate."""

from __future__ import annotations

from piarun.contracts.checks import SchemaError, number, required
from piarun.contracts.json_text import dump, thaw
from piarun.contracts.paths import subject_path
from piarun.model import CheckedItem, Evidence, Outcome, ResourceRef, Unlisted


FIELD = 'kspm_items_v2'
PATH = f'evaluation_summary.{FIELD}'
_CONTEXT = ('uid', 'apiVersion', 'profile')
_OUTCOMES = (Outcome.SECURE, Outcome.INSECURE, Outcome.UNKNOWN, Outcome.NOT_APPLICABLE)
_EXCEPTED = len(_OUTCOMES)


def _subject(item):
    return subject_path(item.resource), isinstance(item.resource, ResourceRef)


def _subjects(items):
    subjects = {}
    for item in items:
        context = subjects.setdefault(_subject(item), {})
        if item.evidence is not None:
            for name in _CONTEXT:
                value = thaw(item.evidence.values.get(name))
                if type(value) is str and name not in context:
                    context[name] = value
    return subjects


def _encoded_evidence(evidence, context):
    if evidence is None:
        return None
    values, mask = thaw(evidence.values), 0
    for index, key in enumerate(_CONTEXT):
        if key in context and key in values and values[key] == context[key]:
            del values[key]
            mask |= 1 << index
    return [evidence.source, values, mask]


def _encoded_items(items, excepted, contexts):
    subjects = {subject: index for index, subject in enumerate(sorted(contexts))}
    evidence, rows = {}, []
    for item in items:
        subject = _subject(item)
        code = _EXCEPTED if id(item) in excepted else _OUTCOMES.index(item.outcome)
        attributes = _encoded_evidence(item.evidence, contexts[subject])
        key = None if attributes is None else dump(attributes)
        if key is not None:
            evidence.setdefault(key, attributes)
        rows.append((subjects[subject], item.setting, item.key, code, key))
    keys = sorted(evidence)
    indexes = {key: index for index, key in enumerate(keys)}
    written = [[subject, setting, key, code, indexes.get(attributes)] for subject, setting, key, code, attributes in rows]
    return written, [evidence[key] for key in keys]


def encode_compact(finding):
    items = finding.items + finding.excepted
    contexts = _subjects(items)
    rows, evidence = _encoded_items(items, {id(item) for item in finding.excepted}, contexts)
    return {
        'subjects': [[path, resource, contexts[path, resource]] for path, resource in sorted(contexts)],
        'evidence': evidence, 'items': rows,
        'unlisted': {'secure': finding.unlisted.secure, 'not_applicable': finding.unlisted.not_applicable},
    }


def _row(values, types, label):
    if type(values) is not list or len(values) != len(types):
        raise SchemaError(PATH, f'invalid {label} row')
    if any(not isinstance(value, expected) for value, expected in zip(values, types)):
        raise SchemaError(PATH, f'invalid {label} column type')
    return values


def _checked_subjects(rows, locate):
    found = {}
    for row in rows:
        name, resource, context = _row(row, (str, bool, dict), 'subject')
        subject = locate(name, resource)
        if subject in found:
            raise SchemaError(PATH, 'duplicate subject entry')
        if not context.keys() <= set(_CONTEXT) or any(type(value) is not str for value in context.values()):
            raise SchemaError(PATH, 'invalid subject context')
        found[subject] = context
    return tuple(found.items())


def _checked_evidence(rows):
    found = {}
    for row in rows:
        source, values, mask = _row(row, (str, dict, int), 'evidence')
        if not source or type(mask) is not int or not 0 <= mask < 1 << len(_CONTEXT):
            raise SchemaError(PATH, 'invalid evidence source or context mask')
        key = dump(row)
        if key in found:
            raise SchemaError(PATH, 'duplicate evidence entry')
        found[key] = (source, values, mask)
    return tuple(found.values())


def _refer(rows, index, seen, label):
    if type(index) is not int or not 0 <= index < len(rows):
        raise SchemaError(PATH, f'unknown {label} reference')
    seen.add(index)
    return rows[index]


def _restore_evidence(encoded, context):
    source, values, mask = encoded
    inherited = tuple(key for index, key in enumerate(_CONTEXT) if mask & (1 << index))
    if any(key not in context or key in values for key in inherited):
        raise SchemaError(PATH, 'invalid evidence context reference')
    return Evidence({**values, **{key: context[key] for key in inherited}}, source)


def _checked_outcome(code, attributes):
    if type(code) is not int or not 0 <= code <= _EXCEPTED:
        raise SchemaError(PATH, 'invalid item outcome')
    outcome = Outcome.INSECURE if code == _EXCEPTED else _OUTCOMES[code]
    if outcome is Outcome.SECURE and not (attributes and attributes.values):
        raise SchemaError(PATH, 'secure item needs observed evidence')
    return outcome


def _decoded_items(rows, subjects, evidence):
    items, excepted, subjects_seen, evidence_seen = [], [], set(), set()
    evidence_cache = {}
    for row in rows:
        ref, setting, key, code, proof = _row(row, (int, str, str, int, (int, type(None))), 'item')
        subject, context = _refer(subjects, ref, subjects_seen, 'subject')
        attributes = None
        if proof is not None:
            encoded = _refer(evidence, proof, evidence_seen, 'evidence')
            cache_key = proof, tuple(sorted(context.items()))
            if cache_key not in evidence_cache:
                evidence_cache[cache_key] = _restore_evidence(encoded, context)
            attributes = evidence_cache[cache_key]
        outcome = _checked_outcome(code, attributes)
        target = excepted if code == _EXCEPTED else items
        target.append(CheckedItem(subject, outcome, attributes, setting, key))
    if len(subjects_seen) != len(subjects) or len(evidence_seen) != len(evidence):
        raise SchemaError(PATH, 'unused subject or evidence entry')
    return tuple(items), tuple(excepted)


def decode_compact(detail, locate):
    required(detail, {'subjects': list, 'evidence': list, 'items': list, 'unlisted': dict}, PATH)
    subjects = _checked_subjects(detail['subjects'], locate)
    evidence = _checked_evidence(detail['evidence'])
    counted = required(detail['unlisted'], {'secure': int, 'not_applicable': int}, PATH)
    unlisted = Unlisted(number(counted, 'secure', PATH), number(counted, 'not_applicable', PATH))
    items, excepted = _decoded_items(detail['items'], subjects, evidence)
    return items, excepted, unlisted
