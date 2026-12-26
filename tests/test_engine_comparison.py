"""The gate of ticket 95: both engines say the same about the same data, except for the differences that are listed.

It stays until the inherited engine goes (ticket 100). A new difference, a changed one and one that disappeared fail alike. The
list and its reasons: docs/pci/PCI-04/ENGINE-DIFFERENCES.md. Everything at once: python -B -m tests.engine_comparison
"""
import functools
import re
from unittest.mock import patch

import pytest

from piarun.model import Outcome
from piarun.rules import declared
from piarun.rules.files import RuleFolder
from tests.engine_comparison import rule_by_rule
from tests.engine_comparison.differences import NOTHING, differences, kind_of
from tests.engine_comparison.everything import Result, compare_provider
from tests.engine_comparison.generated import cases_of
from tests.engine_comparison.judging import INSECURE, SECURE, UNKNOWN, Verdict
from tests.engine_comparison.listed import NO_REASON, problems, read_list
from tests.engine_comparison.rule_by_rule import compare, judge_rule
from tests.engine_comparison.rule_files import PROVIDERS, all_rules
from tests.fixtures import ROOT


# provider: (rule files, with each set of arguments, decided alike as secure and as insecure, conditions, those of them that
# were not both met and not met). A smaller number means that the comparison looks at less than before.
NUMBERS = {'aliyun': (18, 18, 15, 14, 1), 'aws': (340, 392, 391, 620, 8), 'azure': (81, 87, 87, 114, 0),
           'do': (29, 29, 29, 31, 0), 'gcp': (119, 125, 124, 163, 0), 'kubernetes': (174, 179, 146, 381, 3),
           'oci': (10, 10, 10, 8, 0)}
# Rules that no data brings to both outcomes in both engines, and that no listed difference explains.
UNDECIDED = {
    'aliyun': {'ram-user-unused-api-key', 'ram-user-unused-console-password', 'ram-user-with-old-api-key'},
    'aws': {'ec2-security-group-whitelists-non-elastic-ips'},
    'kubernetes': {'daemonset-container-allowing-privilege-escalation'}}
DOCUMENT = ROOT / 'docs/pci/PCI-04/ENGINE-DIFFERENCES.md'

compared = functools.cache(compare_provider)


@pytest.mark.parametrize('provider', PROVIDERS)
def test_only_listed_differences(provider):
    found = problems(provider, compared(provider).differences)
    assert not found, '\n'.join(found)  # pytest would cut a list off.


@pytest.mark.parametrize('provider', PROVIDERS)
def test_rules_were_really_decided(provider):
    """A rule without data is no match."""
    result, alike = compared(provider), compared(provider).decided_alike()
    files, names, (conditions, still_open) = set(result.rules.files), result.rules.names, result.open_conditions()
    assert (len(files), len(names), len(alike), conditions, len(still_open)) == NUMBERS[provider]
    decided_otherwise = {one.rule for one in result.differences
                         if {INSECURE, SECURE} & {one.before.split()[0], one.after.split()[0]}}
    assert set(names) - set(alike) - decided_otherwise == UNDECIDED.get(provider, set())


def test_every_rule_file_of_every_provider_is_compared():
    assert set(NUMBERS) == set(PROVIDERS) and sum(numbers[0] for numbers in NUMBERS.values()) == 771


def test_the_order_of_the_files_is_the_same_on_every_system():
    with patch.object(RuleFolder, 'names', lambda self: tuple(sorted(self._files))):  # As on Linux.
        linux = all_rules('aws').names
    assert linux == all_rules('aws').names and linux != sorted(linux)


RULE = 's3-bucket-no-versioning'


@functools.cache
def _one_rule():
    rules = all_rules('aws')
    return rules.only(rules.names.index(RULE))


def _judged():
    return judge_rule(_one_rule(), RULE, set())[1]


WRONG = {(truth, wrong) for truth, right in declared.OUTCOMES.items() for wrong in Outcome
         if wrong not in (right, Outcome.NOT_APPLICABLE)}


@pytest.mark.parametrize('truth, wrong', sorted(WRONG, key=str))
def test_a_deliberate_fault_in_each_outcome_is_found(truth, wrong):
    """The new engine answers wrongly for one of the three answers, and the gate has to notice."""
    right, cases = declared.OUTCOMES[truth].value, cases_of(_one_rule().new[0], set())
    with patch.dict(declared.OUTCOMES, {truth: wrong}), patch.object(rule_by_rule, 'cases_of', lambda *_: cases):
        found = compare(RULE, _judged())[0]
    assert {(one.before.split()[0], one.after.split()[0]) for one in found if one.item} == {(right, wrong.value)}
    assert any(problem.startswith('new: ') for problem in problems('aws', found))


def test_a_fault_that_also_spoils_the_data_lowers_the_numbers():
    """The data is checked with the new engine, so a fault can leave a case out. Then the rule no longer counts as decided."""
    decided = []
    for fault in ({}, {declared.Truth.MET: Outcome.SECURE}):
        result = Result(_one_rule())
        with patch.dict(declared.OUTCOMES, fault):
            result.add(RULE, _judged())
        decided.append(result.decided_alike())
    assert decided == [[RULE], []]


def _verdict(items, level='danger', status='flagged', lacks_data=False):
    return Verdict(level, status, lacks_data, {name: (outcome, name + suffix) for name, (outcome, suffix) in items.items()})


OLD = {'a': (INSECURE, '.on'), 'b': (SECURE, ''), 'c': (UNKNOWN, '')}
CHANGES = {
    'an insecure item is lost': ({**OLD, 'a': (SECURE, '')}, {}, '1 insecure is lost'),
    'an insecure item is not named': ({name: OLD[name] for name in 'bc'}, {}, '1 insecure is lost'),
    'nobody knows any more': ({**OLD, 'a': (UNKNOWN, '')}, {}, '2 insecure becomes unknown'),
    'unknown looks clean': ({**OLD, 'c': (SECURE, '')}, {}, '3 unknown looks clean'),
    'a new insecure item': ({**OLD, 'd': (INSECURE, '')}, {}, '4 newly insecure'),
    'newly unknown': ({**OLD, 'b': (UNKNOWN, '')}, {}, '5 newly unknown'),
    'another name in the report': ({**OLD, 'a': (INSECURE, '.off')}, {}, '6 the same item under another name'),
    'another level': (OLD, {'level': 'warning'}, '7 other'), 'a gap': (OLD, {'lacks_data': True}, '5 newly unknown')}


@pytest.mark.parametrize('items, more, kind', CHANGES.values(), ids=list(CHANGES))
def test_every_kind_of_difference_has_its_place(items, more, kind):
    assert differences('rule', 'case', _verdict(OLD), _verdict(OLD)) == []
    found, = differences('rule', 'case', _verdict(OLD), _verdict(items, **more))
    assert kind_of(found) == kind


def test_a_missing_finding_is_a_difference():
    found, = differences('rule', 'case', _verdict(OLD), None)
    assert (found.before, found.after, kind_of(found)) == ('flagged', NOTHING, '1 insecure is lost')


def test_the_list_has_no_difference_too_many():
    """One that disappears, or changes only a little, fails like a new one."""
    listed = [one for (provider, one) in read_list() if provider == 'oci']
    assert problems('oci', listed) == [] and problems('oci', listed[1:]) != []
    assert len(problems('oci', [listed[0]._replace(after=SECURE), *listed[1:]])) == 2


def test_every_reason_is_explained_and_has_a_decision():
    rows = dict(re.findall(r'^\| (DIFF-\d+) \|.*\| ([^|]+) \|$', DOCUMENT.read_text(encoding='utf-8'), re.MULTILINE))
    reasons = set(read_list().values())
    assert NO_REASON not in reasons and reasons == set(rows)
    assert all(re.match(r'(Open|Approved by the owner on \d{4}-\d\d-\d\d)', decision) for decision in rows.values())
