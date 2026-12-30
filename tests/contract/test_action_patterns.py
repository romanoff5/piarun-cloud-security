"""Ticket 109: a pattern means the actions that AWS has. The expected answers come from the table and fnmatch."""
import fnmatch
import json
import re

import pytest

from piarun.model import freeze
from piarun.rules import actions
from piarun.rules.answers import Truth
from piarun.rules.operators import ask
from piarun.rules.patterns import covers
from tests.contract.declared import NOW
from tests.fixtures import ROOT


TABLE = json.loads((ROOT / 'piarun/rules/data/aws-actions.json').read_text(encoding='utf-8'))
NAMES = tuple(TABLE['services']['s3']['actions'])
KINDS = ('Get', 'List', 'Put', 'Delete')
FOUR = [f's3:{kind}*' for kind in KINDS]
OTHERS = ['s3:*', *FOUR]


def met(operator, expected, **statement):
    return ask(operator, freeze(statement), expected, NOW).truth is Truth.MET


def answers(**statement):
    """The kinds that a statement covers, 'other' for an action of no kind, and 'every'."""
    found = {kind for kind, pattern in zip(KINDS, FOUR) if met('containAction', pattern, **statement)}
    found |= {'other'} if met('containActionBesides', OTHERS, **statement) else set()
    return found | ({'every'} if met('containEveryAction', 's3:*', **statement) else set())


def meant(pattern):
    """The same from the names of AWS, for a pattern that fits at least one of them."""
    fitting = [name for name in NAMES if fnmatch.fnmatchcase(f's3:{name}'.lower(), pattern.lower())]
    kinds = {next((kind for kind in KINDS if name.startswith(kind)), 'other') for name in fitting}
    return kinds | ({'every'} if len(fitting) == len(NAMES) else set())


def patterns():
    """From every name: each beginning and each end of its words, the name for any service, and its first word as signs."""
    for name in NAMES:
        words = re.findall('[A-Z][a-z0-9]*|[A-Z]+(?![a-z])', name)
        yield from (f's3:{name}', f'*:{name}', f"s3:{'?' * len(words[0])}{name[len(words[0]):]}")
        for place in range(1, len(words)):
            yield from (f"s3:{''.join(words[:place])}*", f"s3:*{''.join(words[place:])}", f's3:*{words[place]}*')


def test_a_pattern_means_the_actions_that_aws_has():
    asked = {*patterns(), 's3:*', 's3:?*', '*', 'S3:*OBJECT'}
    found = {pattern: (answers(Action=pattern), meant(pattern)) for pattern in asked}
    wrong = {pattern: both for pattern, both in found.items() if both[0] != both[1]}
    assert wrong == {}


@pytest.mark.parametrize(('pattern', 'expected'), [
    ('s3:*Object', {'Get', 'Put', 'Delete', 'other'}), ('s3:??????eObject', {'other'}), ('s3:*MultipartUpload', {'other'}),
    ('s3:*Replication', {'Get', 'other'}),  # GetObjectVersionForReplication reads the object.
    ('s3:?????Replication', {'other'}), ('s3:*BucketPolicy', {'Get', 'Put', 'Delete'}), ('s3:CreateJob', {'other'}),
    ('ec2:*', set()), ('s3', set()), ('', set())])
def test_patterns_of_the_ticket(pattern, expected):
    assert answers(Action=pattern) == expected


@pytest.mark.parametrize(('pattern', 'expected'), [
    ('s3:GetNothing', {'Get'}), ('s3:Get*Nothing', {'Get'}), ('s3:RestoreNothing', {'other'}), ('s3:*Nothing', {'other'}),
    ('s3:Nothing*', {'other'}), ('*:*Nothing', {'other'})])
def test_a_name_that_aws_does_not_have_is_never_passed_over(pattern, expected):
    assert answers(Action=pattern) == expected and answers(Action=[pattern, 'iam:PassRole']) == expected


@pytest.mark.parametrize(('patterns_', 'expected'), [
    ('s3:*', set()), ('s3:?*', set()), ('*', set()), (FOUR, {'other'}), ('iam:*', {*KINDS, 'other', 'every'}),
    ('s3:DeleteBucket', {*KINDS, 'other'}), ('s3:*Nothing', {*KINDS, 'other'}),
    ('s3:Delete*', {'Get', 'List', 'Put', 'other'}),
    ([f's3:{name}' for name in NAMES], {*KINDS, 'other'})],
    ids=lambda value: str(sorted(value) if isinstance(value, set) else value)[:40])  # A set has another order in each process.
def test_notaction_leaves_open_what_it_does_not_name_also_what_aws_adds_later(patterns_, expected):
    assert answers(NotAction=patterns_) == expected


@pytest.mark.parametrize('expected', [[], None, 7, {}, [None, 's3:Get*'], ['s3:*', 7], ''], ids=str)
def test_something_besides_needs_actions_to_compare_with(expected):
    assert ask('containActionBesides', freeze({'Action': '*'}), freeze(expected), NOW).truth is Truth.UNKNOWN


def test_the_names_of_aws_are_not_compared_again_for_each_action(monkeypatch):
    """3,000 actions written out in full, and one pattern 500 times. The table has 183 names."""
    calls = []
    monkeypatch.setattr(actions, 'covers', lambda pattern, name: calls.append(name) or covers(pattern, name))
    actions._fitting.cache_clear()
    policy = {'Action': [f's3:GetObject{number}' for number in range(3000)] + ['s3:*Acl'] * 500}
    questions = {'containEveryAction': 's3:*', 'containAction': 's3:List*', 'containActionBesides': OTHERS}
    assert not any(met(operator, expected, **policy) for operator, expected in questions.items())
    assert len(calls) < 12 * 3500


def test_without_a_table_two_patterns_are_compared_as_before():
    """A service that is not in the table, and a pattern of a user for an action that is newer than the table."""
    assert met('containAction', 'sqs:Send*', Action='sqs:*Message') and met('containAction', 's3:New*', Action='s3:*Thing')
    assert not met('containAction', 'sqs:Send*', Action='sqs:Receive*')
    assert met('containActionBesides', ['sqs:*', 'sqs:Send*'], Action='sqs:*Message')
    assert not met('containEveryAction', 'sqs:*', Action='sqs:?*')
