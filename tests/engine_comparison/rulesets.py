"""The rulesets of the product: which rules each engine makes of them, with ID, level and title."""
import collections

from ScoutSuite.core.ruleset import Ruleset
from tests.contract.declared import PRODUCT, product_reader
from tests.engine_comparison.differences import NOTHING, Difference
from tests.engine_comparison.judging import quietly
from tests.engine_comparison.rule_files import ACCOUNT


def _names(provider):
    return sorted(path.stem for path in (PRODUCT / 'providers' / provider / 'rules/rulesets').glob('*.json')
                  if path.stem != 'filters')


def _today(provider, name):
    """{rule ID: [level and title]} of the rules that are switched on and could be read."""
    found = collections.defaultdict(list)
    with quietly():
        ruleset = Ruleset(cloud_provider=provider, filename=name + '.json', account_id=ACCOUNT)
    for rule in (rule for rules in ruleset.rules.values() for rule in rules):
        if rule.enabled and hasattr(rule, 'path'):
            found[rule.key].append((rule.level, rule.description))
    return found


def _new(provider, name):
    """The same for piarun, and the IDs of rules whose service nobody knows."""
    files, reader = product_reader(provider)
    ruleset = reader.read(files.read(f'rulesets/{name}.json'), name)
    found = collections.defaultdict(list)
    for rule in ruleset.rules:
        found[rule.id].append((rule.level.value, rule.text.title))
    return found, [problem.rule for problem in ruleset.problems if problem.rule]


def _texts(rules):
    return ', '.join(level for level, _ in rules) or NOTHING


def compare_rulesets(provider):
    """(number of rulesets, differences)"""
    found, names = [], _names(provider)
    for name in names:
        case, old = f'ruleset-{name}', _today(provider, name)
        new, without_service = _new(provider, name)
        for rule in sorted({*old, *new}):
            if old[rule] != new[rule]:
                before, after = _texts(old[rule]), _texts(new[rule])
                found.append(Difference(rule, case, '', before, after if before != after else f'{after}, another title'))
        found += [Difference(rule, case, '', NOTHING, 'every finding is incomplete') for rule in without_service]
    return len(names), found
