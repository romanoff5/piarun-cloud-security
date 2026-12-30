"""Differences that the owner has approved. Every other one is a problem, and so is an approval that nothing needs any more.

An entry stands for all differences of one kind in one rule. Its digest names them exactly, so a difference that comes later is
not covered by it.
"""
import collections
import hashlib
import json
from pathlib import Path


LIST = Path(__file__).resolve().parents[1] / 'data/rule-differences.json'
FIELDS = {'rule', 'kind', 'number', 'digest', 'reason', 'decision'}


def grouped(differences):
    """{(rule, kind): [difference]}"""
    found = collections.defaultdict(list)
    for one in differences:
        found[one.rule, one.kind].append(one)
    return dict(found)


def digest(differences):
    return hashlib.sha256(json.dumps(sorted(differences)).encode()).hexdigest()[:16]


def entry(rule, kind, differences):
    """The entry for the list. A person adds the reason and the decision."""
    return {'rule': rule, 'kind': kind, 'number': len(differences), 'digest': digest(differences), 'reason': '', 'decision': ''}


def read(path=LIST):
    return json.loads(path.read_text(encoding='utf-8'))


def problems(differences, approved):
    """Messages about everything that is not approved, and about entries of the list that are wrong."""
    entries = {(one.get('rule'), one.get('kind')): one for one in approved}
    found = [f'{rule}: {kind}: two entries in the list' for rule, kind in entries
             if sum((one.get('rule'), one.get('kind')) == (rule, kind) for one in approved) > 1]
    for (rule, kind), one in entries.items():
        if set(one) != FIELDS or not (one['reason'] and one['decision']):
            found.append(f'{rule}: {kind}: the entry needs {", ".join(sorted(FIELDS))}, with a reason and a decision')
    groups = grouped(differences)
    for (rule, kind), group in groups.items():
        known = entries.get((rule, kind))
        if known is None:
            found.append(f'{rule}: {kind}: {len(group)} differences, not approved')
        elif (known.get('number'), known.get('digest')) != (len(group), digest(group)):
            found.append(f'{rule}: {kind}: other differences than the approved ones')
    return found + [f'{rule}: {kind}: approved, but there is no such difference' for rule, kind in entries
                    if (rule, kind) not in groups]
