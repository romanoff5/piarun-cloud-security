"""Every inherited default AWS rule: flagged, clean and unknown as documented, and each case notices a wrong rule."""
import functools
import importlib

import pytest

from tests.contract import adapter_current as scanner
from tests.contract.aws_account import SyntheticAccount
from tests.contract.rule_cases import (
    NO_LONGER_POSSIBLE, RefusingAccount, problems_in_bad_account, problems_in_good_account, problems_without_access)


GROUPS = {name: importlib.import_module('tests.contract.cases.' + name)
          for name in ('iam', 'network', 'edge', 's3', 'databases', 'trails', 'messaging')}
ALL = [pytest.param(name, case, id=f'{name}:{case.rule}') for name, group in GROUPS.items() for case in group.CASES]


@pytest.fixture(scope='module')
def report(tmp_path_factory):
    @functools.cache
    def scan(name, kind):
        group = GROUPS[name]
        account = RefusingAccount(group.REFUSED) if kind == 'refused' else SyntheticAccount(getattr(group.account, kind)())
        options = getattr(group.account, 'OPTIONS', {})
        return scanner.scan_aws(account, group.account.SERVICES, tmp_path_factory.mktemp(name), **options).results()

    return scan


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
def test_careful_account(report, group, case):
    assert problems_in_good_account(report(group, 'good'), case) == []


@pytest.mark.parametrize('group, case', ALL)
def test_without_access(report, group, case):
    assert problems_without_access(report(group, 'refused'), case) == []


@pytest.mark.parametrize('group, case', ALL)
def test_a_wrong_rule_is_noticed(wrong_report, group, case):
    assert problems_in_bad_account(wrong_report(group), case) != []


def test_cases_name_their_source():
    for case in (case for group in GROUPS.values() for case in group.CASES):
        assert case.source.startswith('https://'), case.rule
        assert bool(case.insecure) != (case.rule in NO_LONGER_POSSIBLE), case.rule
        assert set(case.missed) <= set(case.insecure) and not set(case.excess) & set(case.insecure), case.rule
        assert bool(case.missed or case.excess) == bool(case.differs), case.rule
