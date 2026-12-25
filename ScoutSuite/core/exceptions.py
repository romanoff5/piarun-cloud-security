from itertools import zip_longest

from ScoutSuite.core.console import print_debug, print_warning
from ScoutSuite.core.item_identity import KEY_VERSION
from ScoutSuite.output.result_encoder import JavaScriptEncoder


class RuleExceptions:
    """
    Exceptions handling

    An entry is the path of an item. For an element of a list, a second entry adds its key: "PATH KEY". The key then decides,
    and the path alone does not. A path without a key still works, but nobody can say whether it means the same element.
    """

    def __init__(self, file_path=None):
        self.jsrw = JavaScriptEncoder()
        self.exceptions = self.jsrw.load_from_file(file_type='EXCEPTIONS',
                                                   file_path=file_path,
                                                   first_line=True)

    def process(self, cloud_provider):
        for service in self.exceptions:
            for rule in self.exceptions[service]:
                if rule not in cloud_provider.services[service]['findings']:
                    print_debug('Warning:: key error should not be happening')
                    continue
                self._apply(self.exceptions[service][rule], cloud_provider.services[service]['findings'][rule])

    @staticmethod
    def _apply(entries, finding):
        """Move the excepted items of a finding from `items` to `excepted_items`."""
        paths, keys = _meaning(entries)
        kept, excepted, uncertain = [], [], []
        for item, key in zip_longest(finding['items'], finding.get('item_keys', []), fillvalue=''):
            hidden = key in keys or item in paths
            (excepted if hidden else kept).append((item, key))
            if hidden and key and key not in keys:
                uncertain.append(item)
        # Excepted items are kept, so that an export or comparison does not take an exception for a fix.
        finding.update(items=_column(kept, 0), excepted_items=_column(excepted, 0), flagged_items=len(kept))
        if 'item_keys' in finding:
            finding['item_keys'] = _column(kept, 1)
        if uncertain:
            finding['uncertain_exceptions'] = uncertain
            print_warning(f'{len(uncertain)} exceptions name a position in a list, which may be another element now: '
                          + ', '.join(uncertain[:3]))


def _meaning(entries):
    """(paths, keys): paths that decide by themselves, and keys. A path that is also there with a key decides nothing."""
    named = [entry.rsplit(' ', 1) for entry in entries if ' ' + KEY_VERSION in entry]
    return set(entries) - {path for path, _ in named}, {key for _, key in named}


def _column(rows, number):
    return [row[number] for row in rows]
