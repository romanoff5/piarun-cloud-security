"""Compares all rules, display filters and rulesets of two folders."""
import dataclasses
import functools

from tests.rule_comparison.outcomes import compare, generated, made_up, moment_of_accounts, of_account, said, without_an_answer
from tests.rule_comparison.versions import Version, selected, written
from tests.rule_data.accounts import SCANS
from tests.rule_data.by_hand import CASES
from tests.rule_data.judging import INSECURE, SECURE, UNKNOWN


OUTCOMES = {SECURE, INSECURE, UNKNOWN}
# {rule: (outcomes that no made-up data shows, reason)}. The comparison of these rules shows less than that of the others.
UNDECIDED = {
    'ec2-security-group-whitelists-non-elastic-ips': (
        {INSECURE}, 'X-84: it compares an object with networks, so it never decides'),
    'filter ec2-instance-with-open-nacls': (
        {INSECURE}, 'X-82: its path leads to several network ACLs, so it never lists an instance')}


@dataclasses.dataclass(frozen=True)
class Result:
    differences: list
    compared: list  # Names of the rules that are not the same in both versions.


@functools.cache
def _everything(folder, *moment):
    """{name: Rules}. A folder is read once, so nobody may change it afterwards."""
    version = Version(folder)
    return {**version.rules(*moment), **version.filters(*moment)}


@functools.cache
def _sources(folder):
    """{name: everything that is written about a rule}"""
    read = Version(folder).sources()
    return {name: read(one.rules[0], 'filters' if name.startswith('filter ') else 'findings')
            for name, one in _everything(folder).items()}


def _changed(before, after):
    """Names of the rules of which anything is written differently."""
    first, second = _sources(before), _sources(after)
    return [name for name in first if name in second and first[name] != second[name]]


def _in_accounts(names, before, after, accounts):
    """The changed rules judge the resources of synthetic scans, too."""
    found = []
    for account in accounts:
        services, issues = of_account(account)
        for name in names:
            if before[name].rules[0].service in services['as collected']:
                cases = {f'{account}, {variant}': data for variant, data in services.items()}
                found += compare(name, before[name], after[name], cases, issues)
    return found


def undecided(folder):
    """{rule: outcomes that no made-up data shows}"""
    asked, found = set(), {}
    for name, one in _everything(folder).items():
        rule, = one.rules
        data = {**generated(rule, asked), **CASES['aws'].get(rule.file.removesuffix('.json'), {}), **without_an_answer(rule)}
        if missing := OUTCOMES - said(one, data):
            found[name] = missing
    return found


def compare_folders(before, after, accounts=tuple(SCANS['aws'])):
    first, second = _everything(before), _everything(after)
    differences = written(first, second) + selected(Version(before).rulesets(), Version(after).rulesets())
    names, asked = _changed(before, after), (set(), set())
    for name in names:
        differences += compare(name, first[name], second[name], made_up(first[name].rules[0], second[name].rules[0], asked))
    if names and accounts:
        moment = moment_of_accounts()
        differences += _in_accounts(names, _everything(before, moment), _everything(after, moment), accounts)
    return Result(differences, names)
