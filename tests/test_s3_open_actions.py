"""X-96, X-98, ticket 111: an open bucket policy statement has a finding for each kind of actions, or one for all actions."""
import fnmatch
import itertools
import json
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
AWS = json.loads((ROOT / 'piarun/rules/data/aws-actions.json').read_text(encoding='utf-8'))['services']['s3']['actions']
CASES = (
    ({'Action': 's3:*'}, {'star'}),
    ({'Action': 'S3:*'}, {'star'}),
    ({'Action': '*'}, {'star'}),
    ({'Action': ['ec2:Describe*', 's3:*']}, {'star'}),
    ({'NotAction': 'iam:*'}, {'star'}),
    ({'NotAction': ['iam:*', 'sts:*']}, {'star'}),
    ({'Action': 's3:GetObject'}, {'Get'}),
    ({'Action': ['S3:getobject', 's3:PutObject']}, {'Get', 'Put'}),
    ({'NotAction': 's3:DeleteBucket'}, KINDS | {'other'}),
    ({'NotAction': 's3:Delete*'}, KINDS - {'Delete'} | {'other'}),
    ({'NotAction': list(OTHERS)}, KINDS | {'other'}),  # s3:CreateJob and what AWS adds later are still open.
    ({'NotAction': 's3:*'}, set()),
    ({'Action': 'sns:Publish'}, set()),
    *[({'Action': name}, {'other'}) for name in OTHERS],
    ({'Action': 'S3:restoreOBJECT'}, {'other'}),
    ({'Action': 's3:Re*'}, {'other'}),
    ({'Action': ['s3:TagResource', 'ec2:*']}, {'other'}),
    ({'Action': ['s3:GetObject', 's3:RestoreObject']}, {'Get', 'other'}),
    ({'Action': ['s3:GetObject', 's3:ReplicateObject', 's3:BypassGovernanceRetention']}, {'Get', 'other'}),
    ({'Action': [*FOUR, 's3:Re*']}, KINDS | {'other'}),
    ({'Action': ['s3:GetObject', 's3:RestoreObject', 's3:*']}, {'star'}),  # Every action is one finding and not six.
    ({'NotAction': FOUR}, {'other'}),
    ({'NotAction': [*FOUR, 's3:R*']}, {'other'}),
    ({'NotAction': [*FOUR, *OTHERS]}, {'other'}),
    ({'NotAction': [*FOUR, 's3:?*']}, set()),
    ({'Action': 's3:CreateJob'}, {'other'}),  # In a bucket policy it opens nothing. The statement is open all the same.
    ({'Action': 's3:RestoreNothing'}, {'other'}),  # AWS has no such action, but may add it.
    ({'Action': 's3:GetNothing'}, {'Get'}),
    ({'Action': 's3:*Nothing'}, {'other'}),
    ({'Action': 's3:*Object'}, {'Get', 'Put', 'Delete', 'other'}),
    ({'Action': 's3:*Replication'}, {'Get', 'other'}),  # GetObjectVersionForReplication reads the object.
    ({'Action': 's3:?*'}, {'star'}),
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
def test_an_open_statement_is_reported_for_each_kind_that_it_allows(ruleset, actions, reported):
    found = outcomes(ruleset, **actions)
    assert {name for name, outcome in found.items() if outcome is Outcome.INSECURE} == reported
    assert Outcome.UNKNOWN not in found.values()


def test_each_kind_is_judged_as_if_the_others_were_not_there(ruleset):
    """All 31 mixtures of the five: no kind hides another one, and the order of the actions does not matter."""
    single = {'s3:GetObject': 'Get', 's3:ListBucket': 'List', 's3:PutObject': 'Put', 's3:DeleteObject': 'Delete',
              's3:RestoreObject': 'other'}
    for number in range(1, len(single) + 1):
        for chosen in itertools.combinations(single, number):
            found = outcomes(ruleset, Action=list(chosen))
            reported = {name for name, outcome in found.items() if outcome is Outcome.INSECURE}
            assert reported == {single[name] for name in chosen}
            assert found == outcomes(ruleset, Action=list(reversed(chosen)))


@pytest.mark.parametrize('pattern', [
    's3:Re*', 's3:re????eobject', 'S3:*OBJECT', 's3:*Replication', 's3:*MultipartUpload', 's3:*Restore*', '*:RestoreObject',
    's3:Tag*', 's3:Get*', 's3:Create*', 's3:CreateJob', 's3:RestoreNothing', 's3:Restore?Object'])
def test_a_wildcard_means_the_same_other_actions_alone_beside_a_kind_and_in_notaction(ruleset, pattern):
    """The expected answer is that of fnmatch with the names of AWS, not of the operators."""
    meant = [name for name in AWS if fnmatch.fnmatchcase(f's3:{name}'.lower(), pattern.lower())]
    expected = Outcome.SECURE if meant and all(name.startswith(tuple(KINDS)) for name in meant) else Outcome.INSECURE
    assert outcomes(ruleset, Action=pattern)['other'] is expected
    assert outcomes(ruleset, Action=[pattern, 's3:GetObject'])['other'] is expected
    assert outcomes(ruleset, NotAction=pattern)['other'] is Outcome.INSECURE  # None of them names every action.


def test_the_document_has_every_other_action_that_a_bucket_policy_can_concern_and_says_what_is_proven():
    """CreateBucket is left out: the bucket of a bucket policy is there already."""
    rows = re.findall(ROW, TABLE.read_text(encoding='utf-8'), re.MULTILINE)
    assert sorted(name for name, status in rows if status in ('Example', 'Statement')) == sorted(DOCUMENTED)
    assert sorted(name for name, status in rows if status == 'Not confirmed') == sorted(NOT_CONFIRMED)
    concerned = {name for name, types in AWS.items() if {'bucket', 'object'} & set(types)}
    assert {name for name, _ in rows} == {name for name in concerned if not name.startswith(tuple(KINDS))} - {'CreateBucket'}


@pytest.mark.parametrize('changed', [
    {'Effect': 'Deny'}, {'Principal': {'AWS': 'arn:aws:iam::111111111111:root'}},
    {'Condition': {'StringEquals': {'aws:SourceVpce': 'vpce-1'}}}], ids=str)
@pytest.mark.parametrize('actions', [{'Action': 'S3:*'}, {'NotAction': 'iam:*'}, {'Action': 's3:RestoreObject'}], ids=str)
def test_a_statement_that_is_not_for_everyone_is_no_finding(ruleset, actions, changed):
    assert set(outcomes(ruleset, **actions, **changed).values()) == {Outcome.SECURE}


def test_a_statement_without_actions_is_unknown(ruleset):
    assert set(outcomes(ruleset).values()) == {Outcome.UNKNOWN}


@pytest.mark.parametrize('actions', ['s3:RestoreObject', ['s3:GetObject', 's3:RestoreObject']], ids=str)
@pytest.mark.parametrize('unreadable', [{'Condition': {'StringEquals': 'unreadable'}}, {'Principal': {'AWS': 5}}], ids=str)
def test_a_statement_that_cannot_be_read_is_unknown_also_beside_another_kind(ruleset, actions, unreadable):
    assert outcomes(ruleset, Action=actions, **unreadable)['other'] is Outcome.UNKNOWN


def test_a_single_statement_is_read_from_the_answer_of_aws(tmp_path):
    findings = scan(OTHER, bucket_policy(public('s3:RestoreObject')), tmp_path)
    assert [len(items) for items in flagged(findings).values()] == [1]


def test_no_policy_is_no_finding_and_an_unread_one_is_incomplete(tmp_path):
    absent = scan(OTHER, nothing_of(OTHER), tmp_path)[OTHER]
    failed = scan(OTHER, {'s3': {}}, tmp_path, collection_issue=True)[OTHER]
    assert absent['items'] == failed['items'] == []
    assert absent.get('assessment_status') != 'incomplete' and failed['assessment_status'] == 'incomplete'
