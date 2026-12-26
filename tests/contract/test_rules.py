"""Every inherited default AWS rule: flagged, clean and unknown as documented, and each case notices a wrong rule."""
import functools
import importlib

import pytest

from tests.contract import adapter_current as scanner
from tests.contract.aws_account import SyntheticAccount
from tests.contract.canonical import findings_of
from tests.contract.new_findings import NEW, with_new_findings
from tests.contract.rule_cases import (
    NO_LONGER_POSSIBLE, RefusingAccount, problems_in_bad_account, problems_in_good_account, problems_without_access)


GROUPS = {name: importlib.import_module('tests.contract.cases.' + name)
          for name in ('iam', 'network', 'edge', 's3', 'databases', 'trails', 'messaging')}
ALL = [pytest.param(name, case, id=f'{name}:{case.rule}') for name, group in GROUPS.items() for case in group.CASES]

# AWS writes "not_supported" as password_enabled of the root user. For docs/pci/RULE-FORMAT.md this is neither true nor false.
# The rule has to say what it means for the root user. Ticket 95 decides this before the scanner uses the new engine.
UNKNOWN_FOR_NEW = {'iam-unused-credentials-not-disabled': ['1 items unknown', 'evidence is incomplete']}


@pytest.fixture(scope='module')
def inherited_report(tmp_path_factory):
    @functools.cache
    def scan(name, kind):
        group = GROUPS[name]
        account = RefusingAccount(group.REFUSED) if kind == 'refused' else SyntheticAccount(getattr(group.account, kind)())
        options = getattr(group.account, 'OPTIONS', {})
        return scanner.scan_aws(account, group.account.SERVICES, tmp_path_factory.mktemp(name), **options).results()

    return scan


@pytest.fixture(scope='module', params=['inherited engine', NEW])
def report(request, inherited_report):
    """The same collected data, judged by each engine."""
    return inherited_report if request.param != NEW else functools.cache(
        lambda name, kind: with_new_findings(inherited_report(name, kind)))


@pytest.fixture(scope='module')
def wrong_report(tmp_path_factory):
    @functools.cache
    def scan(name):
        account = GROUPS[name].account
        with scanner.inverted_conditions():
            return scanner.scan_aws(SyntheticAccount(account.bad()), account.SERVICES, tmp_path_factory.mktemp(name),
                                    **getattr(account, 'OPTIONS', {})).results()

    return scan


@pytest.mark.parametrize('group, case', ALL)
def test_bad_account(report, group, case):
    assert problems_in_bad_account(report(group, 'bad'), case) == []


@pytest.mark.parametrize('group, case', ALL)
def test_careful_account(request, report, group, case):
    expected = UNKNOWN_FOR_NEW.get(case.rule, []) if NEW in request.node.callspec.id else []
    assert problems_in_good_account(report(group, 'good'), case) == expected


@pytest.mark.parametrize('group, case', ALL)
def test_without_access(report, group, case):
    assert problems_without_access(report(group, 'refused'), case) == []


@pytest.mark.parametrize('group, case', ALL)
def test_a_wrong_rule_is_noticed(wrong_report, group, case):
    assert problems_in_bad_account(wrong_report(group), case) != []


@pytest.mark.parametrize('group', GROUPS)
def test_evidence_never_calls_insecure_what_no_rule_flags(report, group):
    """Both look at the same resources. A rule that compares another field than its evidence would look clean."""
    silent = [rule for _, rule, finding in findings_of(report(group, 'bad')) if not finding['items']
              and (finding.get('evaluation_summary') or {}).get('counts', {}).get('insecure')]
    assert silent == []


def test_cases_name_their_source():
    for case in (case for group in GROUPS.values() for case in group.CASES):
        assert case.source.startswith('https://'), case.rule
        assert bool(case.insecure) != (case.rule in NO_LONGER_POSSIBLE), case.rule
        assert set(case.missed) <= set(case.insecure) and not set(case.excess) & set(case.insecure), case.rule
        assert bool(case.missed or case.excess) == bool(case.differs), case.rule
