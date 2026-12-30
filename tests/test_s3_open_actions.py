"""X-96 and X-98: a bucket policy statement for everyone is reported by one of three rules, however it names the actions."""
import re

import pytest

from piarun.model import Outcome
from tests.contract.declared import evaluate, inventory_of, product_reader
from tests.fixtures import ROOT
from tests.rule_runs import nothing_of
from tests.test_p6b_danger_rules import bucket_policy, evaluate as scan, flagged, public


FILES = ('s3-bucket-world-policy-star.json', 's3-bucket-world-policy-arg.json', 's3-bucket-world-policy-other.json')
OTHER = 's3-bucket-world-policy-other'
TABLE = ROOT / 'docs/pci/PCI-06/S3-OTHER-ACTIONS.md'
ROW = r'^\| `(\w+)` \|[^|]*\| (?:object|bucket) \| ([^|]+) \|'  # The action and its status.
KINDS = {'Get', 'List', 'Put', 'Delete'}
FOUR = [f's3:{kind}*' for kind in ('Get', 'List', 'Put', 'Delete')]
# For a bucket or an object, and of none of the four kinds. Sources and what is proven: docs/pci/PCI-06/S3-OTHER-ACTIONS.md
DOCUMENTED = (
    'AbortMultipartUpload', 'BypassGovernanceRetention', 'ObjectOwnerOverrideToBucketOwner', 'ReplicateDelete',
    'ReplicateObject', 'ReplicateTags', 'RestoreObject', 'UpdateObjectEncryption', 'CreateBucketMetadataTableConfiguration',
    'UpdateBucketMetadataInventoryTableConfiguration', 'UpdateBucketMetadataJournalTableConfiguration')
NOT_CONFIRMED = (  # No page says that a bucket policy can allow it.
    'AllowVendedLogDeliveryForResource', 'InitiateReplication', 'PauseReplication', 'ReplicateObjectAnnotation', 'TagResource',
    'UntagResource', 'UpdateBucketMetadataAnnotationTableConfiguration')
OTHERS = tuple('s3:' + name for name in (*DOCUMENTED, *NOT_CONFIRMED))
CASES = (
    ({'Action': 's3:*'}, {'star'}),
    ({'Action': 'S3:*'}, {'star'}),
    ({'Action': '*'}, {'star'}),
    ({'Action': ['ec2:Describe*', 's3:*']}, {'star'}),
    ({'NotAction': 'iam:*'}, {'star'}),
    ({'NotAction': ['iam:*', 'sts:*']}, {'star'}),
    ({'Action': 's3:GetObject'}, {'Get'}),
    ({'Action': ['S3:getobject', 's3:PutObject']}, {'Get', 'Put'}),
    ({'NotAction': 's3:DeleteBucket'}, KINDS),
    ({'NotAction': 's3:Delete*'}, KINDS - {'Delete'}),
    ({'NotAction': 's3:*'}, set()),
    ({'Action': 'sns:Publish'}, set()),
    *[({'Action': name}, {'other'}) for name in OTHERS],
    ({'Action': 'S3:restoreOBJECT'}, {'other'}),
    ({'Action': 's3:Re*'}, {'other'}),
    ({'Action': ['s3:TagResource', 'ec2:*']}, {'other'}),
    ({'Action': ['s3:GetObject', 's3:RestoreObject']}, {'Get'}),  # The other action has no finding: ticket 111.
    ({'NotAction': FOUR}, {'other'}),
    ({'NotAction': [*FOUR, 's3:R*']}, {'other'}),
    ({'NotAction': [*FOUR, *OTHERS]}, set()),
    ({'Action': 's3:CreateJob'}, set()),  # A bucket policy cannot allow it.
    ({'Action': 's3:RestoreNothing'}, set()),  # AWS has no such action: ticket 109.
)


@pytest.fixture(scope='module')
def ruleset():
    files, reader = product_reader('aws')
    rules = files.read('rulesets/default.json')['rules']
    found = reader.read({'rules': {name: rules[name] for name in FILES}}, 'x-96')
    assert found.problems == () and len(found.rules) == 2 + len(KINDS)
    return found


def outcomes(ruleset, **statement):
    """{'star' or the kind of actions: what the rule says about the one statement}"""
    policy = {'Statement': [{'Effect': 'Allow', 'Principal': '*', 'Resource': 'arn:aws:s3:::one/*', **statement}]}
    bucket = {'id': 'one', 'name': 'one', 'policy_collection_status': 'success', 'policy': policy}
    findings = evaluate(ruleset, inventory_of({'s3': {'buckets': {'one': bucket}, 'buckets_count': 1}}))
    assert {finding.numbers.checked for finding in findings.values()} == {1}
    short = {name: name.removeprefix('s3-bucket-world-').removesuffix('-policy').removeprefix('policy-') for name in findings}
    return {short[name]: finding.items[0].outcome for name, finding in findings.items()}


@pytest.mark.parametrize(('actions', 'reported'), CASES, ids=[str(actions) for actions, _ in CASES])
def test_an_open_statement_is_reported_once_for_what_it_allows(ruleset, actions, reported):
    found = outcomes(ruleset, **actions)
    assert {name for name, outcome in found.items() if outcome is Outcome.INSECURE} == reported
    assert Outcome.UNKNOWN not in found.values()


def test_a_pattern_with_actions_of_several_kinds_is_left_to_the_rules_beside_it(ruleset):
    """It is also reported as List, which is wrong: X-99, ticket 109. The rules beside it are not repaired here."""
    found = outcomes(ruleset, Action='s3:*Object')
    assert {found[kind] for kind in ('Get', 'Put', 'Delete')} == {Outcome.INSECURE} and found['other'] is Outcome.SECURE


def test_the_table_of_actions_is_that_of_the_rule_and_says_what_is_proven():
    rows = re.findall(ROW, TABLE.read_text(encoding='utf-8'), re.MULTILINE)
    assert sorted(name for name, status in rows if status in ('Example', 'Statement')) == sorted(DOCUMENTED)
    assert sorted(name for name, status in rows if status == 'Not confirmed') == sorted(NOT_CONFIRMED)
    text = (ROOT / 'ScoutSuite/providers/aws/rules/findings' / FILES[-1]).read_text(encoding='utf-8')
    assert sorted(set(re.findall(r'"s3:(\w+)"', text))) == sorted(name for name, _ in rows)


@pytest.mark.parametrize('changed', [
    {'Effect': 'Deny'}, {'Principal': {'AWS': 'arn:aws:iam::111111111111:root'}},
    {'Condition': {'StringEquals': {'aws:SourceVpce': 'vpce-1'}}}], ids=str)
@pytest.mark.parametrize('actions', [{'Action': 'S3:*'}, {'NotAction': 'iam:*'}, {'Action': 's3:RestoreObject'}], ids=str)
def test_a_statement_that_is_not_for_everyone_is_no_finding(ruleset, actions, changed):
    assert set(outcomes(ruleset, **actions, **changed).values()) == {Outcome.SECURE}


def test_a_statement_without_actions_is_unknown(ruleset):
    assert set(outcomes(ruleset).values()) == {Outcome.UNKNOWN}


def test_a_condition_that_cannot_be_read_is_unknown(ruleset):
    found = outcomes(ruleset, Action='s3:RestoreObject', Condition={'StringEquals': 'unreadable'})
    assert found['other'] is Outcome.UNKNOWN


def test_a_single_statement_is_read_from_the_answer_of_aws(tmp_path):
    findings = scan(OTHER, bucket_policy(public('s3:RestoreObject')), tmp_path)
    assert [len(items) for items in flagged(findings).values()] == [1]


def test_no_policy_is_no_finding_and_an_unread_one_is_incomplete(tmp_path):
    absent = scan(OTHER, nothing_of(OTHER), tmp_path)[OTHER]
    failed = scan(OTHER, {'s3': {}}, tmp_path, collection_issue=True)[OTHER]
    assert absent['items'] == failed['items'] == []
    assert absent.get('assessment_status') != 'incomplete' and failed['assessment_status'] == 'incomplete'
