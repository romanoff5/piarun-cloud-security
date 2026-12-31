"""Every rule file of a provider, once for each set of arguments that a ruleset gives it."""
import dataclasses
import json

from tests.contract.declared import NOW, PRODUCT, product_reader


ACCOUNT = '111111111111'  # As in tests/contract/model_samples.py.
PROVIDERS = sorted(path.name for path in (PRODUCT / 'providers').iterdir() if (path / 'rules').is_dir())


@dataclasses.dataclass(frozen=True)
class Rules:
    provider: str
    rules: tuple

    def only(self, *positions):
        """These rules alone."""
        return Rules(self.provider, tuple(self.rules[position] for position in positions))

    @property
    def names(self):
        """The rule ID, and a number if two entries have the same."""
        return [rule.id + (f' ({count})' if (count := self._earlier(position)) else '')
                for position, rule in enumerate(self.rules)]

    def _earlier(self, position):
        return sum(1 for rule in self.rules[:position] if rule.id == self.rules[position].id)


def _rulesets(names):
    """default and detailed come first, because the level there is that of the rule. A profile can have another one."""
    found = [name for name in names if name.startswith('rulesets/') and name != 'rulesets/filters.json']
    first = [name for name in ('rulesets/default.json', 'rulesets/detailed.json') if name in found]
    return first + [name for name in found if name not in first]


def _entries(files):
    """{rule file: entries with different arguments}. A file that no ruleset names has no arguments."""
    # The first rule with a long included file asks its questions, so the order decides the data. Linux sorts names with capital
    # letters first, and Windows does not.
    names = sorted(files.names(), key=str.lower)
    found = {name.split('/')[1]: {} for name in names if name.startswith('findings/')}
    for name in _rulesets(names):
        for rule, entries in files.read(name)['rules'].items():
            for entry in entries if rule in found else ():
                arguments = entry.get('args') or []
                one = {'enabled': True, 'level': entry.get('level', 'danger'), 'args': arguments}
                found[rule].setdefault(json.dumps(arguments), one)
    return {rule: list(entries.values()) or [{'enabled': True, 'level': 'danger'}] for rule, entries in found.items()}


def all_rules(provider, now=NOW, folder=None):
    """Reads each entry alone, so that nothing is renamed because of another entry. folder: instead of the product's rules."""
    files, reader = product_reader(provider, now=now, folder=folder)
    return Rules(provider, tuple(rule for name, entries in _entries(files).items() for entry in entries
                                 for rule in reader.read({'rules': {name: [entry]}}, provider).rules))
