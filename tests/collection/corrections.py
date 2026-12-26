"""What the service models of the SDK do not say about answers of AWS. Each correction changes a generated answer.

Sources: the API references of the services, https://docs.aws.amazon.com/index.html, one page for each operation.
"""
import base64
import json

from tests.collection.model_answers import MOMENT, POLICY
from tests.contract.accounts.iam_api import REPORT_COLUMNS, credential_report
from tests.contract.aws_account import REGION


def for_each_name(member, asked):
    """The answer has one entry for each name that was asked for, under this name."""
    def correct(answer, request):
        entry = next(iter(answer[member].values()))
        return {**answer, member: {name: entry for name in request[asked]}}
    return correct


def one_for_each(member, asked, name):
    """A list with one element for each name that was asked for."""
    def correct(answer, request):
        element = answer[member][0]
        return {**answer, member: [{**element, name: wanted} for wanted in request[asked]]}
    return correct


def of_the_vpc(answer, request):
    """The request names a VPC in a filter, and everything in the answer is in it."""
    wanted = [value for item in request.get('Filters') or [] if item['Name'] in ('vpc-id', 'attachment.vpc-id', 'resource-id')
              for value in item['Values']]

    def replaced(node):
        if isinstance(node, list):
            return [replaced(item) for item in node]
        if isinstance(node, dict):
            return {key: wanted[0] if key == 'VpcId' else replaced(value) for key, value in node.items()}
        return node

    return replaced(answer) if wanted else answer


def acl_entries(answer, request):
    """Protocols are numbers written as text, and a rule is for incoming or for outgoing traffic."""
    answer = of_the_vpc(answer, request)
    for acl in answer.get('NetworkAcls', ()):
        acl['Entries'] = [{**entry, 'Protocol': '6', 'Egress': egress, 'RuleNumber': 100}
                          for entry in acl.get('Entries', ()) for egress in (False, True)]
    return answer


def users_report(answer, request):
    """The credential report is a CSV file."""
    dates = {column: MOMENT.isoformat() for column in REPORT_COLUMNS
             if column.endswith(('_time', '_used', '_changed', '_rotated'))}
    used = {'password_enabled': 'true', 'mfa_active': 'true', 'access_key_1_active': 'true', **dates}
    report = credential_report({'<root_account>': dates, 'UserName-11': used, 'UserName-22': dates})
    return {**answer, 'Content': report['Content']}


def root_event(answer, request):
    """The event itself is a text with JSON: a change that the root user made."""
    text = json.dumps({
        'userIdentity': {'type': 'Root'}, 'readOnly': False, 'eventType': 'AwsApiCall', 'managementEvent': True})
    return {**answer, 'Events': [{**event, 'CloudTrailEvent': text} for event in answer['Events']]}


def topic_settings(answer, request):
    """The API reference lists the names of the settings, the model does not."""
    return {'Attributes': {'TopicArn': request['TopicArn'], 'Owner': 'owner', 'DisplayName': 'display', 'Policy': POLICY,
                           'DeliveryPolicy': '{"http": {"defaultHealthyRetryPolicy": {"numRetries": 3}}}',
                           'EffectiveDeliveryPolicy': '{"http": {"defaultHealthyRetryPolicy": {"numRetries": 4}}}',
                           'KmsMasterKeyId': 'alias/topics', 'SubscriptionsConfirmed': '2'}}


def encrypted(answer, request):
    """One rule with one of the three algorithms for buckets; the model has one more."""
    for rule in answer['ServerSideEncryptionConfiguration']['Rules']:
        rule['ApplyServerSideEncryptionByDefault'] = {
            **rule.get('ApplyServerSideEncryptionByDefault', {}), 'SSEAlgorithm': 'aws:kms'}
    return answer


def named(kind):
    """The ARN of an IAM resource says what it is."""
    def correct(answer, request):
        def replaced(node):
            if isinstance(node, list):
                return [replaced(item) for item in node]
            if isinstance(node, dict):
                return {key: replaced(value) for key, value in node.items()}
            return node.replace(':resource/', f':{kind}/') if isinstance(node, str) else node
        return replaced(answer)
    return correct


def readable_environment(answer, request):
    """AWS sends either the variables of a function or the error why it cannot."""
    for function in answer.get('Functions', ()):
        function.get('Environment', {}).pop('Error', None)
    return answer


def user_data(answer, request):
    """The start script of an instance is encoded."""
    return {**answer, 'UserData': {'Value': base64.b64encode(b'#!/bin/sh\necho started\n').decode()}}


def policies_of(answer, request):
    """All generated policies belong to the customer, so the list of those from AWS is empty."""
    return {**named('policy')(answer, request), **({'Policies': []} if request.get('Scope') == 'AWS' else {})}


CORRECTIONS = {
    'ec2:DescribeInstanceAttribute': user_data,
    **{f'iam:{operation}{kind.capitalize()}{more}': named(kind) for kind in ('user', 'role', 'group')
       for operation, more in (('Get', ''), ('List', 's'))},
    'iam:ListPolicies': policies_of, 'iam:GetPolicy': named('policy'),
    'iam:GenerateCredentialReport': lambda answer, request: {'State': 'COMPLETE'},
    'iam:GetCredentialReport': users_report,
    'cloudtrail:LookupEvents': root_event,
    'sns:GetTopicAttributes': topic_settings,
    's3:GetBucketEncryption': encrypted,
    'lambda:ListFunctions': readable_environment,
    's3:GetBucketLocation': lambda answer, request: {'LocationConstraint': REGION},
    'ses:GetIdentityDkimAttributes': for_each_name('DkimAttributes', 'Identities'),
    'ses:GetIdentityPolicies': for_each_name('Policies', 'PolicyNames'),
    'codebuild:BatchGetProjects': one_for_each('projects', 'names', 'name'),
    'ec2:DescribeInstances': of_the_vpc, 'ec2:DescribeSecurityGroups': of_the_vpc, 'ec2:DescribeNetworkInterfaces': of_the_vpc,
    'ec2:DescribeSubnets': of_the_vpc, 'ec2:DescribeNetworkAcls': acl_entries,
}
