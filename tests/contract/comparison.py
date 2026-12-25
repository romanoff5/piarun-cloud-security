"""Compare two saved reports by meaning, and tell which differences nobody may approve."""
import collections

from tests.contract.canonical import canonical


Difference = collections.namedtuple('Difference', 'kind record before after')
LOST, ADDED, CHANGED, FALSE_CLEAN, LOWER_LEVEL = 'lost', 'added', 'changed', 'false clean', 'lower level'
LEVELS = {'danger': 3, 'warning': 2, 'review': 1}
CLEAN, NOT_CLEAN = ('passed', 'not_applicable'), ('flagged', 'incomplete')


def _finding_change(before, after):
    if before is None:
        return ADDED
    if after is None:
        return LOST
    if after[1] in CLEAN and before[1] in NOT_CLEAN:
        return FALSE_CLEAN
    return LOWER_LEVEL if LEVELS.get(after[0], 0) < LEVELS.get(before[0], 0) else CHANGED


def compare(before, after):
    """Differences in meaning between two results. An empty list means that both say the same."""
    old, new = canonical(before), canonical(after)
    differences = []
    for kind in ('resource', 'item', 'gap'):
        for record in sorted(set(old[kind]) | set(new[kind]), key=str):
            one, two = old[kind][record], new[kind][record]
            if one != two:
                differences.append(Difference(LOST if one > two else ADDED, (kind, *record), one, two))
    for record in sorted(set(old['finding']) | set(new['finding'])):
        one, two = old['finding'].get(record), new['finding'].get(record)
        if one != two:
            differences.append(Difference(_finding_change(one, two), ('finding', *record), one, two))
    return differences


def never_acceptable(difference):
    """A lost resource, a lower level, and unknown or flagged becoming clean."""
    return difference.kind in (FALSE_CLEAN, LOWER_LEVEL) or difference.kind == LOST and difference.record[0] == 'resource'


def unexplained(differences, approved=()):
    """Differences that no approval covers. An approval is (record, class, reason) and is written where the comparison is made.

    The class says who is right: "approved" for an intended change, "old defect", or "new defect", which explains nothing.
    """
    explained = {record for record, verdict, reason in approved if verdict in ('approved', 'old defect') and reason}
    return [difference for difference in differences if difference.record not in explained or never_acceptable(difference)]
