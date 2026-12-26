"""Names, ARNs and the account of a session, as AWS modules expect them from their base."""
from types import SimpleNamespace

import pytest

from piarun.providers import aws


@pytest.mark.parametrize('resource', ['topic', 'volume/vol-1', 'bucket/*'])
def test_an_arn_has_its_parts_in_order(resource):
    expected = 'arn:aws-cn:sns:cn-north-1:111111111111:' + resource
    assert aws.format_arn('aws-cn', 'sns', 'cn-north-1', '111111111111', resource) == expected


def test_an_arn_without_region_and_account():
    assert aws.format_arn('aws', 's3', '', '', 'bucket') == 'arn:aws:s3:::bucket'


@pytest.mark.parametrize('tags, expected', [
    ([{'Key': 'Name', 'Value': 'web'}], 'web'), ([{'Key': 'Name', 'Value': ''}], 'i-1'), ([], 'i-1'), (None, 'i-1'),
    ([{'Key': 'name', 'Value': 'web'}], 'i-1'), ([{'Key': 'Name', 'Value': 'a'}, {'Key': 'Name', 'Value': 'b'}], 'b')],
    ids=['tag', 'empty tag', 'no tags', 'no list', 'other case', 'two'])
def test_the_name_is_the_tag_or_the_identifier(tags, expected):
    source, target = {'InstanceId': 'i-1', **({} if tags is None else {'Tags': tags})}, {}
    assert aws.get_name(source, target, 'InstanceId') == expected and target == {'name': expected}


def test_copied_keys_are_there_even_if_aws_left_them_out():
    target = {'State': 'old', 'Other': 1}
    aws.get_keys({'State': 'on', 'Extra': 2}, target, ['State', 'Missing'])
    assert target == {'State': 'on', 'Missing': None, 'Other': 1}


def test_account_and_partition_come_from_the_identity():
    asked = []

    def client(service):
        asked.append(service)
        return SimpleNamespace(get_caller_identity=lambda: {'Arn': 'arn:aws-us-gov:sts::222222222222:assumed-role/a/b'})

    session = SimpleNamespace(client=client)
    assert (aws.get_partition_name(session), aws.get_aws_account_id(session)) == ('aws-us-gov', '222222222222')
    assert asked == ['sts', 'sts'] and aws.get_caller_identity(session)['Arn'].startswith('arn:aws-us-gov')


@pytest.mark.parametrize('document, expected', [
    ({'Statement': {'Effect': 'Allow'}}, {'Statement': [{'Effect': 'Allow'}]}),
    ({'Statement': [{'Effect': 'Allow'}]}, {'Statement': [{'Effect': 'Allow'}]}), (None, None), ('text', 'text')])
def test_a_policy_has_a_list_of_statements(document, expected):
    assert aws.normalize_policy_statements(document) == expected


def test_the_place_of_resources_without_a_vpc():
    assert aws.ec2_classic == 'EC2-Classic'
