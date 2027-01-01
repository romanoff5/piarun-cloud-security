"""Which identities have an IAM policy that can apply to a bucket."""
import json

import pytest

from tests.contract.joined_services import iam, join, join_with_failure, role


def statement(action='s3:GetObject', resource='*', **more):
    return {'Effect': 'Allow', 'Action': action, 'Resource': resource, **more}


def but(resource, **more):
    return {'Effect': 'Allow', 'Action': 's3:*', 'NotResource': resource, **more}


def policy(*statements, holders=('r1',), **more):
    document = {'Version': '2012-10-17', 'Statement': list(statements)}
    return {'name': 'p', 'PolicyDocument': document, 'attached_to': {'roles': [{'id': name} for name in holders]}, **more}


def account(*policies, partition='aws', roles=None):
    """Two buckets, `logs-a` and `data`, and one role."""
    services = {'iam': iam(**(roles or {'r1': role('r1')})), 's3': {'buckets': {
        f'scoutid-{name}': {'name': name, 'arn': f'arn:{partition}:s3:::{name}/*'} for name in ('logs-a', 'data')}}}
    services['iam']['policies'] = {f'p{number}': found for number, found in enumerate(policies, 1)}
    return services


def allowed(services, how=join):
    """The names of the buckets that say that some role has a policy for them."""
    return {bucket['name'] for bucket in how(services)['s3']['buckets'].values() if bucket.get('roles')}


BOTH, LOGS, DATA, NONE = {'logs-a', 'data'}, {'logs-a'}, {'data'}, set()


@pytest.mark.parametrize('found,expected', [
    (statement(), BOTH), (statement('*'), BOTH), (statement('s3:*', 'arn:aws:s3:::*'), BOTH), (statement('S3:getobject'), BOTH),
    (statement(resource='arn:aws:s3:::*/reports'), BOTH), (statement('s3:ListAllMyBuckets'), NONE), (statement('sqs:*'), NONE),
    (statement(['sqs:*', 's3:PutObject']), BOTH), (statement(Effect='Deny'), NONE),
    (statement(resource='arn:aws:sqs:::*'), NONE), (statement(resource='arn:aws:s3:::other'), NONE)])
def test_a_bucket_names_who_has_a_policy_for_every_bucket(found, expected):
    assert allowed(account(policy(found))) == expected


@pytest.mark.parametrize('resource,expected', [
    ('arn:aws:s3:::data', DATA), ('arn:aws:s3:::data/*', DATA), ('arn:aws:s3:::data/reports/2026.csv', DATA),
    ('arn:aws:s3:::logs-*', LOGS), ('arn:aws:s3:::logs-?', LOGS), ('arn:aws:s3:::logs-?/key', LOGS), ('arn:aws:s3:::l*a', LOGS),
    ('arn:aws:s3:::l*/x', LOGS), ('arn:aws:s3:::logs', NONE), ('arn:aws:s3:::data-2', NONE), ('arn:aws:s3:::DATA', NONE),
    (['arn:aws:s3:::data', 'arn:aws:s3:::logs-a/*'], BOTH), ('arn:aws:s3:::d.ta', NONE), ('arn:aws:s3', BOTH),
    ('arn:aws:s3:eu-west-1:111111111111:accesspoint/data', NONE), ('arn:aws:s3:::${aws:username}', BOTH),
    ('arn:aws:s3:::logs-${aws:username}/*', LOGS), ('arn:*:s3:::data', DATA), ('arn:aws-cn:s3:::data', NONE), ('data', NONE)])
def test_a_policy_can_name_buckets_and_objects_with_patterns(resource, expected):
    assert allowed(account(policy(statement(resource=resource)))) == expected


@pytest.mark.parametrize('partition', ['aws', 'aws-us-gov', 'aws-cn'])
def test_a_bucket_belongs_to_the_partition_of_its_arn(partition):
    others = {'aws', 'aws-us-gov', 'aws-cn'} - {partition}
    assert allowed(account(policy(statement(resource=f'arn:{partition}:s3:::data')), partition=partition)) == DATA
    assert allowed(account(*[policy(statement(resource=f'arn:{other}:s3:::*')) for other in others], partition=partition)) == NONE


@pytest.mark.parametrize('resource,expected', [
    (['arn:aws:s3:::data', 'arn:aws:s3:::data/*'], LOGS), ('arn:aws:s3:::data*', LOGS), ('arn:aws:s3:::data', BOTH),
    ('arn:aws:s3:::data/*', BOTH), (['arn:aws:s3:::data', 'arn:aws:s3:::data/secret/*'], BOTH), ('*', NONE),
    ('arn:aws:s3:::*', NONE), ('arn:aws:sqs:::*', BOTH), ('arn:aws-cn:s3:::*', BOTH), ('arn:aws:s3:::${aws:username}*', BOTH)])
def test_what_a_policy_leaves_out_is_everything_but_these_buckets(resource, expected):
    """All entries of one statement count together, and a bucket is out only with all of its objects."""
    assert allowed(account(policy(but(resource)))) == expected


def test_two_statements_that_leave_out_different_buckets_allow_both():
    first, second = (but([f'arn:aws:s3:::{name}*']) for name in ('data', 'logs-a'))
    assert allowed(account(policy(first, second))) == BOTH


@pytest.mark.parametrize('actions,expected', [
    ('iam:*', BOTH), (['iam:*', 's3:DeleteBucket'], BOTH), ('s3:*', NONE), (['ec2:*', 'S*'], NONE)])
def test_a_policy_for_all_other_actions_is_for_buckets_too(actions, expected):
    assert allowed(account(policy({'Effect': 'Allow', 'NotAction': actions, 'Resource': '*'}))) == expected


def test_the_policies_of_an_identity_add_up():
    known = {'r1': {**role('r1'), 'inline_policies': {'i1': policy(statement(Condition={'Bool': {'aws:SecureTransport': True}}))}}}
    services = account(policy(statement()), policy(statement('s3:GetBucketAcl', 'arn:aws:s3:::data')), roles=known)
    bucket = join(services)['s3']['buckets']['scoutid-data']
    inline = {'i1': {'condition': {'Bool': {'aws:SecureTransport': True}}}}
    assert (bucket['roles_count'], bucket['roles']) == (1, {'r1': {
        'policies': {'p1': {'condition': None}, 'p2': {'condition': None}}, 'inline_policies': inline}})


def test_statements_of_one_policy_are_alternatives():
    secure, network = {'Bool': {'aws:SecureTransport': True}}, {'IpAddress': {'aws:SourceIp': '192.0.2.0/24'}}
    for conditions in ([secure, None], [None, secure], [secure, network]):
        statements = [statement(**({'Condition': condition} if condition else {})) for condition in conditions]
        found = join(account(policy(*statements)))['s3']['buckets']['scoutid-data']['roles']['r1']['policies']
        assert found == {'p1': {'condition': None, 'conditions': conditions}}


def test_a_policy_that_nobody_has_does_not_count():
    assert allowed(account(policy(statement(), holders=()), policy(statement(), attachment_count=0))) == NONE


def test_an_unread_policy_makes_the_list_incomplete():
    unread = {**policy(), 'PolicyDocument': None}  # IAM has a gap for it.
    services = join(account(unread, policy(statement(resource='arn:aws:s3:::data'))))
    assert {bucket['name']: (bucket['iam_policies_unread'], bucket.get('roles_count'))
            for bucket in services['s3']['buckets'].values()} == {'logs-a': (1, None), 'data': (1, 1)}


@pytest.mark.parametrize('damaged', [{'Effect': 'Allow', 'Action': 's3:*'}, {'Action': 's3:*', 'Resource': '*'}, statement(resource=None)])
def test_a_damaged_policy_costs_only_itself(damaged):
    services = account(policy(damaged), policy(statement(resource='arn:aws:s3:::data')))
    assert allowed(services, join_with_failure) == DATA
    assert services['s3']['buckets']['scoutid-data'].get('iam_policies_unread', 1) == 1


def test_a_saved_report_gives_the_same_identities():
    services = account(policy(statement(resource='arn:aws:s3:::data')))
    services['s3']['buckets']['scoutid-logs-a'].update(roles={'r1': {}}, roles_count=1)  # What an older version thought.
    first = json.loads(json.dumps(join(services)))
    assert allowed(first) == DATA and join(json.loads(json.dumps(first)))['s3'] == first['s3']
