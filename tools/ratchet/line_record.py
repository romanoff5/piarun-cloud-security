"""The recorded numbers of inherited lines: what a valid record is, and which changes of it are allowed.

audited      the numbers of the audited commit. They never change.
adjustments  changes of the counting rules. They replace no code, so each one is named with its size and approval.
rollbacks    approved returns of inherited code, for example when a replacement is reverted.
rules        digest of the counting rules. lines: the numbers now. not_counted: production files without countable lines.
"""
import collections
from typing import Any, NamedTuple

FIELDS = {'audited', 'adjustments', 'rollbacks', 'rules', 'not_counted', 'lines'}
LISTS = ('adjustments', 'rollbacks')
TEXTS = ('date', 'ticket', 'approval', 'reason')


class State(NamedTuple):
    """What a check compares. former: the earlier commit, counted with the rules of today. before: its record, or None."""
    record: dict[str, Any]
    before: dict[str, Any] | None
    counted: dict[str, int]
    former: dict[str, int]
    rules: str
    not_counted: set[str]
    unsorted: set[str]


def _each(*numbers):
    """(phase, its number in each of the dictionaries)"""
    for phase in sorted(set().union(*numbers)):
        yield phase, *(row.get(phase, 0) for row in numbers)


def total(entries):
    """{phase: sum of the lines of these entries}"""
    lines = collections.Counter()
    for entry in entries:
        lines.update(entry['lines'])
    return lines


def new_entries(state, name):
    """Entries that the earlier commit does not have. Without an earlier record nothing is new: there is no difference."""
    return state.record[name][len(state.before[name]):] if state.before else []


def form_problems(record):
    if set(record) != FIELDS:
        return [f'the record has other fields: {sorted(set(record) ^ FIELDS)}']
    found = [f'{name} {number}: {field} is missing' for name in LISTS for number, entry in enumerate(record[name], 1)
             for field in (*TEXTS, 'lines') if not entry.get(field)]
    return found + [f'{path}: not counted, without a reason' for path, reason in record['not_counted'].items() if not reason]


def number_problems(state):
    """The recorded numbers against the code, the earlier commit and the audit."""
    record, found = state.record, []
    returned = total(new_entries(state, 'rollbacks'))
    more = +total(record['adjustments']) + +total(record['rollbacks'])
    for phase, now, real, former, back, audited, extra in _each(
            record['lines'], state.counted, state.former, returned, record['audited'], more):
        if real > former + back:
            found.append(f'{phase}: {real} inherited lines, allowed {former + back}')
        if real != now:
            found.append(f'{phase}: {real} inherited lines, recorded {now}' + ('. Run "update"' if real < now else ''))
        if now > audited + extra:
            found.append(f'{phase}: {now} inherited lines, more than the {audited + extra} of the audited commit')
    return found


def rule_problems(state):
    """What is counted, and how. A smaller number must not come from here without being named."""
    named = set(state.record['not_counted'])
    return [*(['the counting rules changed. Run "update"'] if state.record['rules'] != state.rules else []),
            *(f'{path}: not counted, and not named in the record' for path in sorted(state.not_counted - named)),
            *(f'{path}: named as not counted, but it is counted or gone' for path in sorted(named - state.not_counted)),
            *(f'{folder}/: is it production? tools/ratchet/inherited.py must say so' for folder in sorted(state.unsorted))]


def history_problems(state):
    """What may only grow at the end, and the size of new adjustments."""
    record, before = state.record, state.before
    if before is None:
        return []
    found = [] if record['audited'] == before['audited'] else ['the numbers of the audited commit were changed']
    found += [f'an earlier entry of {name} was changed or removed' for name in LISTS
              if record[name][:len(before[name])] != before[name]]
    for phase, former, recorded, named in _each(state.former, before['lines'], total(new_entries(state, 'adjustments'))):
        if former - recorded != named:
            found.append(f'{phase}: the counting rules change the number by {former - recorded:+}, adjustments name {named:+}')
    return found


def problems(state):
    return form_problems(state.record) or [*rule_problems(state), *history_problems(state), *number_problems(state)]
