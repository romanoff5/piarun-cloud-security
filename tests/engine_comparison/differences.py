"""Differences between two verdicts, each named exactly, in the order of their risk."""
import collections

from tests.engine_comparison.judging import FAILED, INSECURE, SECURE, UNKNOWN


Difference = collections.namedtuple('Difference', 'rule case item before after')
NOTHING = 'nothing'  # An engine does not name this item at all.
NOT_NAMED = 'not named, and the finding is incomplete'
CLEAN = (SECURE, NOTHING)


def kind_of(difference):
    """The kinds in the order of their risk."""
    before, after = difference.before, difference.after
    if before.startswith((INSECURE, 'flagged')) and not after.startswith((INSECURE, 'flagged')):
        return '1 insecure is lost' if after in CLEAN else '2 insecure becomes unknown'
    if before.startswith((UNKNOWN, 'incomplete')) and after.startswith((*CLEAN, 'passed', 'not_applicable', 'complete')):
        return '3 unknown looks clean'
    if after.startswith(INSECURE):
        return '6 the same item under another name' if before.startswith(INSECURE) else '4 newly insecure'
    return '5 newly unknown' if after.startswith((UNKNOWN, NOT_NAMED, 'incomplete')) else '7 other'


def _owner(path, bases):
    """The item that a path means. The path of an insecure item can have the marked setting at its end."""
    fitting = [base for base in bases if path == base or path.startswith(base + '.')]
    return max(fitting, key=len, default=path)


def side_by_side(old, new):
    """{item: (what today's engine says, what piarun says)}. Each says (outcome, path in the report), or None."""
    before = old.items
    if FAILED in dict(before.values()):  # An error is an unknown item, whatever it was about.
        before = {path: (UNKNOWN if said[0] == UNKNOWN else FAILED, path) for path, said in new.items.items()}
    after = {_owner(path, before): said for path, said in new.items.items()}
    return {path: (before.get(path), after.get(path)) for path in sorted({*before, *after})}


def differences(rule, case, old, new):
    """old, new: verdicts of one rule."""
    if old is None or new is None:
        return [] if old is new else [Difference(rule, case, '', *(
            NOTHING if one is None else one.status for one in (old, new)))]
    found = [Difference(rule, case, path, *_said(before, after, new.lacks_data))
             for path, (before, after) in side_by_side(old, new).items() if before != after]
    if found or (old.status, old.level, old.lacks_data) == (new.status, new.level, new.lacks_data):
        return found
    return [Difference(rule, case, '', *_state(old, new))]


def _said(old, new, lacks_data):
    outcomes = [old[0] if old else NOTHING, new[0] if new else NOT_NAMED if lacks_data else NOTHING]
    return outcomes if outcomes[0] != outcomes[1] else [f'{outcome} as {one[1]}' for outcome, one in zip(outcomes, (old, new))]


def _state(old, new):
    """The finding as a whole, for the same outcomes of all items."""
    if (old.status, old.level) != (new.status, new.level):
        states = [one.status if old.level == new.level else f'{one.status}, {one.level}' for one in (old, new)]
    else:
        states = ['incomplete' if one.lacks_data else 'complete' for one in (old, new)]
    return [state if one.items else f'{state}, no items' for state, one in zip(states, (old, new))]
