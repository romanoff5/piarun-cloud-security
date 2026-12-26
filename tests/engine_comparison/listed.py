"""The list of known differences: tests/data/engine-differences.json. docs/pci/PCI-04/ENGINE-DIFFERENCES.md explains it.

Each one is named exactly, under the ID of its reason. An owner's decision is in the document, and nothing here sets it.
"""
import collections
import json

from tests.engine_comparison.differences import Difference
from tests.fixtures import DATA


FILE = DATA / 'engine-differences.json'
NO_REASON = 'without a reason'  # New ones. The gate does not accept them.


def _each(providers):
    changes = ((provider, rule, change, place) for provider, rules in providers.items() for rule, changed in rules.items()
               for change, places in changed.items() for place in places)
    for provider, rule, change, place in changes:
        yield provider, Difference(rule, *place.split(' | '), *change.split(' > '))


def read_list():
    """{(provider, difference): ID of its reason}. A difference under two reasons is a mistake."""
    found = {}
    for reason, providers in json.loads(FILE.read_text(encoding='utf-8'))['differences'].items():
        for one in _each(providers):
            if one in found:
                raise ValueError(f'{one} is listed twice')
            found[one] = reason
    return found


def write_list(found, reason_of):
    """found: {provider: differences}. reason_of: (provider, difference) to a reason. Text with one line for each change."""
    lists = collections.defaultdict(lambda: collections.defaultdict(dict))
    for provider, differences in found.items():
        for one in sorted(set(differences)):
            rules = lists[reason_of((provider, one))][provider]
            rules.setdefault(one.rule, {}).setdefault(f'{one.before} > {one.after}', []).append(f'{one.case} | {one.item}')
    about = 'Differences between both engines (tests/engine_comparison). Explained in docs/pci/PCI-04/ENGINE-DIFFERENCES.md'
    text = json.dumps({'about': about, 'differences': dict(sorted(lists.items()))}, indent=1, ensure_ascii=False)
    FILE.write_text(text + '\n', encoding='utf-8', newline='\n')


def problems(provider, found):
    """What keeps the list of a provider from being exactly the differences that were found."""
    known = {one: reason for (where, one), reason in read_list().items() if where == provider}
    new = [f'new: {one}' for one in sorted(set(found) - set(known))]
    gone = [f'gone, take it from the list: {one}' for one in sorted(set(known) - set(found))]
    return new + gone + [f'without a reason: {one}' for one, reason in known.items() if reason == NO_REASON]
