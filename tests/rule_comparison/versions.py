"""What is written in two versions of the rule files, compared without any data.

A version is a folder with findings, rulesets, conditions and filters. Texts may change, and nothing else may without approval.
"""
import collections
import dataclasses
import json
import re

from tests.contract.declared import NOW, product_reader
from tests.rule_data.rule_files import Rules, all_rules


# rule: the rule ID, with a number if several entries have it, or the name of a ruleset. case, item: where it was seen.
Difference = collections.namedtuple('Difference', 'kind rule case item before after')
TEXTS = ('description', 'rationale', 'remediation', 'references')  # Written anew by PCI-06.
SETTING, RULESET, GONE, NEW = 'setting', 'ruleset', 'rule is gone', 'rule is new'
FILTERS = 'filters.json'
PROVIDER = 'aws'
INCLUDED = re.compile(r'_INCLUDE_\(([^)]+)\)')


@dataclasses.dataclass(frozen=True)
class Version:
    folder: object

    def rules(self, now=NOW):
        """{name: Rules with this one alone}, for each set of arguments."""
        rules = all_rules(PROVIDER, now, self.folder)
        return {name: rules.only(position) for position, name in enumerate(rules.names)}

    def filters(self, now=NOW):
        """The display filters of a report, under names that no rule has."""
        files, reader = product_reader(PROVIDER, 'filters', now, self.folder)
        found = reader.read(files.read(f'rulesets/{FILTERS}'), 'filters').rules
        return {f'filter {rule.id}': Rules(PROVIDER, (rule,)) for rule in found}

    def rulesets(self):
        """{name: content}"""
        files, _ = product_reader(PROVIDER, folder=self.folder)
        return {name.split('/')[1]: files.read(name) for name in files.names() if name.startswith('rulesets/')}

    def sources(self):
        """A function that gives everything that decides about a rule: its file, the files it includes, level and arguments."""
        files, _ = product_reader(PROVIDER, folder=self.folder)

        def read(name):
            text = json.dumps(files.read(name), sort_keys=True)
            return [text, *(part for other in INCLUDED.findall(text) for part in read(other))]

        def of(rule, kind):
            return [*read(f'{kind}/{rule.file}'), rule.level, rule.arguments]

        return of


def _text(value):
    return value if isinstance(value, str) else json.dumps(value, sort_keys=True, default=str)


def _changed(kind, rule, item, before, after):
    return [] if before == after else [Difference(kind, rule, '', item, _text(before), _text(after))]


def _settings(rule):
    """Everything of a rule file that is neither a text nor a condition, with its arguments filled in."""
    fields = {name: value for name, value in rule.fields.items() if name not in (*TEXTS, 'conditions')}
    return {**fields, 'level': rule.level.value, 'number of arguments': len(rule.arguments), 'file': rule.file}


def _of_rule(name, before, after):
    old, new = _settings(before.rules[0]), _settings(after.rules[0])
    return [one for field in sorted({*old, *new}) for one in _changed(SETTING, name, field, old.get(field), new.get(field))]


def written(before, after):
    """Differences between the rules of two versions, {name: Rules} each."""
    missing = [Difference(GONE, name, '', '', 'there', 'gone') for name in before if name not in after]
    added = [Difference(NEW, name, '', '', 'not there', 'there') for name in after if name not in before]
    both = [one for name in before if name in after for one in _of_rule(name, before[name], after[name])]
    return missing + added + both


def _entries(content):
    """{rule file and number of its entry: whether it is enabled, level, arguments}"""
    return {f'{file} {number}': [entry.get('enabled'), entry.get('level'), entry.get('args') or []]
            for file, entries in content['rules'].items() for number, entry in enumerate(entries, 1)}


def selected(before, after):
    """Differences between the rulesets of two versions. What a ruleset says about itself is a text."""
    found = []
    for name in sorted({*before, *after}):
        if name not in before or name not in after:
            found += _changed(RULESET, name, '', name in before, name in after)
            continue
        old, new = before[name], after[name]
        for part in sorted({*old, *new} - {'about', 'rules'}):
            found += _changed(RULESET, name, part, old.get(part), new.get(part))
        old, new = _entries(old), _entries(new)
        for entry in sorted({*old, *new}):
            found += _changed(RULESET, name, entry, old.get(entry), new.get(entry))
    return found
