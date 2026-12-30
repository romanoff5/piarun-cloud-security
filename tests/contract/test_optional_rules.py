"""Inherited AWS rules that the default ruleset does not enable: flagged, clean, unknown and without a resource.

They have no evidence policy, so a report never calls their service complete. These tests look at the items instead.
"""
import functools
import importlib
import json

import pytest

from tests.contract import adapter_current as scanner
from tests.contract.aws_account import SyntheticAccount
from tests.contract.canonical import findings_of, status_of
from tests.contract.declared import PRODUCT
from tests.contract.rule_cases import RefusingAccount, problems_in_bad_account


GROUPS = {name: importlib.import_module('tests.contract.optional_cases.' + name) for name in ('alarms', 'iam', 'network')}
ALL = [pytest.param(name, case, id=f'{name}:{case.rule}') for name, group in GROUPS.items() for case in group.CASES]
NEVER_DECIDES = {'ec2-security-group-whitelists-non-elastic-ips'}  # X-84
# AWS requires three of four kinds of characters if the account has no policy, so each single kind can be missing.
WITHOUT_A_RESOURCE = {'iam-password-policy-no-' + kind + '-required' for kind in ('lowercase', 'uppercase', 'number', 'symbol')}


def options_of(group, folder):
    """A ruleset with the rules of the cases, as the default one has them, and the networks that the user knows."""
    default = json.loads((PRODUCT / 'providers/aws/rules/rulesets/default.json').read_text(encoding='utf-8'))['rules']
    files = {f'{case.file}.json' for case in group.CASES}
    rules = {name: [{**entry, 'enabled': True} for entry in default[name]] for name in sorted(files)}
    contents = {'ruleset': {'about': 'synthetic', 'rules': rules}, 'ip_ranges': getattr(group.account, 'KNOWN', None)}
    paths = {name: folder / f'{name}.json' for name, content in contents.items() if content}
    for name, path in paths.items():
        path.write_text(json.dumps(contents[name]), encoding='utf-8')
    return {name: [str(path)] if name == 'ip_ranges' else str(path) for name, path in paths.items()}


@pytest.fixture(scope='module')
def scan(tmp_path_factory):
    @functools.cache
    def findings(name, kind):
        group, folder = GROUPS[name], tmp_path_factory.mktemp(name)
        account = {'refused': lambda: RefusingAccount(group.REFUSED), 'empty': SyntheticAccount}.get(
            kind, lambda: SyntheticAccount(getattr(group.account, kind)()))()
        return scanner.scan_aws(account, group.account.SERVICES, folder, **options_of(group, folder)).results()

    return findings


def finding_of(results, rule):
    return next(finding for _, name, finding in findings_of(results) if name == rule)


@pytest.mark.parametrize('group, case', ALL)
def test_bad_account(scan, group, case):
    results = scan(group, 'bad')
    assert problems_in_bad_account(results, case) == []
    assert bool(finding_of(results, case.rule).get('undetermined_items')) == (case.rule in NEVER_DECIDES)


@pytest.mark.parametrize('group, case', ALL)
def test_careful_account(scan, group, case):
    finding = finding_of(scan(group, 'good'), case.rule)
    assert finding['items'] == [] and finding['checked_items'] > 0
    assert bool(finding.get('undetermined_items')) == (case.rule in NEVER_DECIDES)


@pytest.mark.parametrize('group, case', ALL)
def test_without_access(scan, group, case):
    results = scan(group, 'refused')
    finding = finding_of(results, case.rule)
    assert (finding['items'], finding['checked_items'], status_of(finding)) == ([], 0, 'incomplete')
    assert any(issue['status'] == 'denied' for issue in results['collection_status']['issues'])


@pytest.mark.parametrize('group, case', ALL)
def test_without_a_resource(scan, group, case):
    finding = finding_of(scan(group, 'empty'), case.rule)
    expected = 1 if case.rule in WITHOUT_A_RESOURCE else 0
    assert (len(finding['items']), finding['checked_items']) == (expected, expected)
    assert not finding.get('undetermined_items')


@pytest.mark.parametrize('group', GROUPS)
def test_a_wrong_rule_is_noticed(scan, tmp_path, group):
    module = GROUPS[group]
    with scanner.inverted_conditions():
        results = scanner.scan_aws(SyntheticAccount(module.account.bad()), module.account.SERVICES, tmp_path,
                                   **options_of(module, tmp_path)).results()
    assert {case.rule for case in module.CASES if not problems_in_bad_account(results, case)} <= NEVER_DECIDES


def test_a_filter_without_an_alarm_is_not_noticed(scan):
    """X-85: these rules look at filters only. The rule cloudwatch-security-metric-alerting-missing looks at alarms, too."""
    results = scan('alarms', 'silent')
    assert not any(finding_of(results, case.rule)['items'] for case in GROUPS['alarms'].CASES)


def test_cases_name_their_source():
    for case in (case for group in GROUPS.values() for case in group.CASES):
        assert case.source.startswith('https://docs.aws.amazon.com/') and case.insecure, case.rule
        assert set(case.missed) <= set(case.insecure) and bool(case.missed) == bool(case.differs), case.rule
