"""Every rule file of a provider as both engines read it, once for each set of arguments that a ruleset gives it."""
import copy
import dataclasses
import json
from pathlib import Path
import tempfile

from ScoutSuite.core.ruleset import Ruleset
from tests.contract.declared import PRODUCT, product_reader


ACCOUNT = '111111111111'  # As in tests/contract/model_samples.py.
PROVIDERS = sorted(path.name for path in (PRODUCT / 'providers').iterdir() if (path / 'rules').is_dir())


@dataclasses.dataclass(frozen=True)
class Rules:
    """The same rules for both engines. old: a Ruleset of the scanner. new: rules of piarun, by position as in old."""

    provider: str
    old: Ruleset
    new: tuple
    files: tuple

    def only(self, *positions):
        """These rules alone."""
        old = copy.copy(self.old)
        flat = _flat(self.old)
        old.rules = {}
        for position in positions:
            old.rules.setdefault(self.files[position], []).append(flat[position])
        return Rules(self.provider, old, *(tuple(part[position] for position in positions) for part in (self.new, self.files)))

    @property
    def names(self):
        """The rule ID, and a number if two entries have the same."""
        return [rule.id + (f' ({count})' if (count := self._earlier(position)) else '')
                for position, rule in enumerate(self.new)]

    def _earlier(self, position):
        return sum(1 for rule in self.new[:position] if rule.id == self.new[position].id)


def _flat(ruleset):
    return [rule for rules in ruleset.rules.values() for rule in rules]


def _entries(files):
    """{rule file: entries with different arguments}. A file that no ruleset names has no arguments."""
    # The first rule with a long included file asks its questions, so the order decides the data. Linux sorts names with capital
    # letters first, and Windows does not.
    names = sorted(files.names(), key=str.lower)
    found = {name.split('/')[1]: {} for name in names if name.startswith('findings/')}
    for name in (name for name in names if name.startswith('rulesets/') and name != 'rulesets/filters.json'):
        for rule, entries in files.read(name)['rules'].items():
            for entry in entries if rule in found else ():
                arguments = entry.get('args') or []
                one = {'enabled': True, 'level': entry.get('level', 'danger'), 'args': arguments}
                found[rule].setdefault(json.dumps(arguments), one)
    return {rule: list(entries.values()) or [{'enabled': True, 'level': 'danger'}] for rule, entries in found.items()}


def scanner_ruleset(provider, content):
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / 'ruleset.json'
        file.write_text(json.dumps(content), encoding='utf-8')
        return Ruleset(cloud_provider=provider, filename=str(file), account_id=ACCOUNT)


def all_rules(provider):
    """Reads each entry alone for the new engine, so that nothing is renamed because of another entry."""
    files, reader = product_reader(provider)
    entries = _entries(files)
    new = [(rule, name) for name, chosen in entries.items() for entry in chosen
           for rule in reader.read({'rules': {name: [entry]}}, provider).rules]
    old = scanner_ruleset(provider, {'about': 'Every rule file', 'rules': entries})
    assert len(new) == len(_flat(old))
    return Rules(provider, old, *map(tuple, zip(*new)))
