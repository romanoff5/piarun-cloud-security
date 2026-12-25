"""PCI-02A: a comparison without a usable value is unknown, not clean (D-02)."""
import copy
import re

import pytest

from ScoutSuite.core import conditions
from ScoutSuite.core.undetermined import decide, evaluate
from tests.contract import adapter_current as scanner
from tests.contract.other_accounts import azure_storage_account
from tests.contract.verdicts import verdict
from tests.fixtures import ROOT


NUMBERS, ACCOUNT = [80, 443], '111111111111'
POLICY = {'Effect': 'Allow', 'Action': 's3:GetObject', 'Resource': '*'}
ROLE, OTHER = f'arn:aws:iam::{ACCOUNT}:role/a', 'arn:aws:iam::222222222222:role/a'
# operator: (expected value, value that meets the condition, value that does not, malformed value)
COMPARISONS = {
    'equal': ('on', 'on', 'off', None), 'notEqual': ('on', 'off', 'on', 'on'),
    'lessThan': ('5', 4, 5, 'x'), 'lessOrEqual': ('5', 5, 6, 'x'),
    'moreThan': ('5', 6, 5, 'x'), 'moreOrEqual': ('5', 5, 4, 'x'),
    'true': ('', True, False, 'x'), 'false': ('', 'False', 'true', 'x'), 'notTrue': ('', False, True, 'x'),
    'lengthLessThan': ('2', [1], [1, 2], 7), 'lengthMoreThan': ('1', [1, 2], [1], 7), 'lengthEqual': ('1', [1], [], 7),
    'withKey': ('a', {'a': 1}, {'b': 1}, 7), 'withoutKey': ('a', {'b': 1}, {'a': 1}, 7),
    'withKeyCaseInsensitive': ('A', {'a': 1}, {'b': 1}, 7), 'withoutKeyCaseInsensitive': ('A', {'b': 1}, {'a': 1}, 7),
    'containString': ('a', 'abc', 'xyz', None), 'notContainString': ('a', 'xyz', 'abc', 'abc'),
    'containAtLeastOneOf': (['a'], ['a', 'b'], ['b'], None), 'containNoneOf': (['a'], ['b'], ['a'], ['a']),
    'containAtLeastOneDifferentFrom': (['a'], ['b'], ['a'], None), 'containAtLeastOneMatching': ('a.*', ['ab'], ['b'], 7),
    'match': ('a.*', 'ab', 'b', None), 'notMatch': ('a.*', 'b', 'ab', 'ab'), 'matchInList': ('a.*', ['ab'], ['b'], 7),
    'priorToDate': ('2020-01-01', '2019-01-01', '2021-01-01', 'x'),
    'olderThan': (['90', 'days'], '2001-01-01', '2999-01-01', 'x'),
    'newerThan': (['90', 'days'], '2999-01-01', '2001-01-01', 'x'),
    'inSubnets': (['10.0.0.0/8'], '10.1.0.0/16', '192.0.2.0/24', 'x'),
    'notInSubnets': (['10.0.0.0/8'], '192.0.2.0/24', '10.1.0.0/16', 'x'),
    'isSubnetRange': ('', '10.0.0.0/24', '10.0.0.1/32', 'x'), 'isPrivateSubnet': ('', '10.0.0.0/8', '8.8.8.0/24', 'x'),
    'isPublicSubnet': ('', '8.8.8.0/24', '10.0.0.0/8', 'x'), 'portsInPortList': (NUMBERS, '1-100', '1-50', 7),
    'openToEveryoneWith': ('::/1', [{'CIDR': '::/1'}, {'CIDR': '8000::/1'}], [{'CIDR': '::/1'}], 7),
    'containAction': ('s3:GetObject', POLICY, {**POLICY, 'Action': 'ec2:RunInstances'}, 'x'),
    'notContainAction': ('s3:GetObject', {**POLICY, 'Action': 'ec2:RunInstances'}, POLICY, 'x'),
    'containAtLeastOneAction': (['s3:GetObject'], POLICY, {**POLICY, 'Action': 'ec2:RunInstances'}, 'x'),
    'isCrossAccount': (ACCOUNT, OTHER, ROLE, 7), 'isSameAccount': (ACCOUNT, ROLE, OTHER, 7),
    'allowsEveryone': ('', POLICY, {**POLICY, 'Condition': {'StringEquals': {'aws:SourceVpc': 'vpc-1'}}}, 'x'),
    'isAccountRoot': (ACCOUNT, {'AWS': ACCOUNT}, {'AWS': OTHER}, {'AWS': [7]}),
}
# Without a value, "different from" and "contains none of" are met. The item is flagged, as before.
MET_WITHOUT_VALUE = {'notEqual', 'notContainString', 'containNoneOf', 'notMatch'}
# operator: (expected value, value that meets the condition, value that does not, answer without a value)
ABSENCE = {'null': ('', None, 'x', True), 'notNull': ('', 'x', None, False),
           'empty': ('', {}, {'a': 1}, False), 'notEmpty': ('', {'a': 1}, {}, True)}


def test_every_operator_has_a_case():
    source = (ROOT / 'ScoutSuite/core/conditions.py').read_text(encoding='utf-8')
    tests = re.findall(r"if test (?:==|in) (.+):\n", source)
    assert {name for test in tests for name in re.findall(r"'(\w+)'", test)} == set(COMPARISONS) | set(ABSENCE)


@pytest.mark.parametrize('operator', COMPARISONS)
def test_a_comparison_needs_a_value(operator):
    expected, met, unmet, malformed = COMPARISONS[operator]
    assert decide(met, operator, expected) is True
    assert decide(unmet, operator, expected) is False
    assert decide(None, operator, expected) is (True if operator in MET_WITHOUT_VALUE else None)
    if malformed != unmet:
        assert decide(malformed, operator, expected) is None


@pytest.mark.parametrize('operator', ABSENCE)
def test_a_question_about_absence_has_an_answer(operator):
    expected, met, unmet, without = ABSENCE[operator]
    assert (decide(met, operator, expected), decide(unmet, operator, expected)) == (True, False)
    assert decide(None, operator, expected) is without


def test_equal_to_none_asks_for_absence():
    assert decide(None, 'equal', 'None') is True and decide(None, 'notEqual', 'None') is False


@pytest.mark.parametrize('condition, result', [
    (['and', ['s.x', 'true', ''], ['s.none', 'true', '']], None),
    (['and', ['s.y', 'true', ''], ['s.none', 'true', '']], False),
    (['or', ['s.x', 'true', ''], ['s.none', 'true', '']], True), (['or', ['s.y', 'true', ''], ['s.none', 'true', '']], None),
    (['and', ['s.x', 'true', ''], ['or', ['s.y', 'true', ''], ['s.none', 'true', '']]], None), ([], True)])
def test_a_deciding_part_outweighs_an_unknown_one(condition, result):
    services = {'s': {'x': True, 'y': False, 'none': None}}
    assert evaluate(services, ['s'], condition) is result
    assert conditions.pass_conditions(services, ['s'], copy.deepcopy(condition)) is (result is True)


@pytest.mark.parametrize('value, status', [(False, 'flagged'), (True, 'passed'), (None, 'incomplete'), ('x', 'incomplete')])
def test_an_azure_account_without_the_setting_is_not_clean(tmp_path, value, status):
    run = scanner.scan_azure_storage([azure_storage_account('one', https_only=value)], tmp_path, strict_completeness=True)
    results = run.results()
    found = verdict(results, 'storageaccount-account-allowing-clear-text')
    assert found.status == status and len(found.flagged) == (status == 'flagged')
    finding = results['services']['storageaccounts']['findings']['storageaccount-account-allowing-clear-text']
    assert len(finding.get('undetermined_items', [])) == (status == 'incomplete')
    if status == 'incomplete':
        assert run.exit_code == 201 and results['last_run']['summary']['storageaccounts']['status'] in ('incomplete', 'issues')
