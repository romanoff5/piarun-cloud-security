"""SNS, SQS, SES, ACM, CloudFormation and Config, and a Region without a trail."""
import json

from tests.contract.accounts import trails
from tests.contract.aws_account import ACCOUNT, NOW, OTHER_ACCOUNT, REGION, days_ago


SERVICES = ('sns', 'sqs', 'ses', 'acm', 'cloudformation', 'config', 'cloudtrail')
TOPIC_ACTIONS = ('Publish', 'Subscribe', 'AddPermission', 'RemovePermission', 'GetTopicAttributes', 'SetTopicAttributes',
                 'ListSubscriptionsByTopic', 'DeleteTopic')
QUEUE_ACTIONS = ('SendMessage', 'ReceiveMessage', 'PurgeQueue', 'DeleteMessage', 'ChangeMessageVisibility',
                 'GetQueueAttributes', 'GetQueueUrl')
MAIL_ACTIONS = ('SendEmail', 'SendRawEmail')
EVERYONE = {'AWS': '*'}
PARTNER = {'AWS': f'arn:aws:iam::{OTHER_ACCOUNT}:root'}
OWNER_ONLY = {'StringEquals': {'AWS:SourceOwner': ACCOUNT}}  # The policy that SNS gives a new topic.


def _statement(action, principal='*', **more):
    return {'Effect': 'Allow', 'Principal': principal, 'Action': action, 'Resource': '*', **more}


# name: the statement of its policy, or None. DKIM: (enabled, status of the verification).
GOOD_TOPICS = {'topic-new': _statement([f'SNS:{action}' for action in TOPIC_ACTIONS], EVERYONE, Condition=OWNER_ONLY),
               'topic-partner': _statement('SNS:Publish', PARTNER), 'topic-closed': {**_statement('SNS:*'), 'Effect': 'Deny'}}
BAD_TOPICS = {**{f'topic-{action}': _statement(f'SNS:{action}', EVERYONE) for action in TOPIC_ACTIONS},
              'topic-star': _statement('SNS:*')}
GOOD_QUEUES = {'queue-new': None, 'queue-partner': _statement('sqs:SendMessage', PARTNER),
               'queue-topic': _statement('sqs:SendMessage', Condition={'ArnEquals': {'aws:SourceArn': 'arn:aws:sns:::t'}})}
BAD_QUEUES = {**{f'queue-{action}': _statement(f'sqs:{action}', EVERYONE) for action in QUEUE_ACTIONS},
              'queue-star': _statement('sqs:*'), 'queue-plain': None}
GOOD_MAIL = {'good.example.com': ((True, 'Success'), _statement('ses:SendEmail', PARTNER)),
             'alerts@example.com': ((True, 'Pending'), None)}  # The status is only for domains.
BAD_MAIL = {'nodkim.example.com': ((False, 'NotStarted'), None), 'pending.example.com': ((True, 'Pending'), None),
            **{f'{action.lower()}.example.com': ((True, 'Success'), _statement(f'ses:{action}')) for action in MAIL_ACTIONS}}

IN_USE, ISSUED = [f'arn:aws:elasticloadbalancing:{REGION}:{ACCOUNT}:loadbalancer/app/a/1'], {'Type': 'AMAZON_ISSUED'}
GOOD_CERTIFICATES = {'good.example.com': (200, IN_USE, 'ENABLED'), 'unused.example.com': (9, [], 'ENABLED')}
BAD_CERTIFICATES = {'soon.example.com': (30, IN_USE, 'ENABLED'), 'expired.example.com': (-1, IN_USE, 'ENABLED'),
                    'hidden.example.com': (200, IN_USE, 'DISABLED')}
GOOD_STACKS, BAD_STACKS = {'stack-plain': {}}, {'stack-role': {'RoleARN': f'arn:aws:iam::{ACCOUNT}:role/deploy'}}


def _policy(statement):
    return json.dumps({'Version': '2012-10-17', 'Statement': [statement]})


def _topic_answers(topics):
    def attributes(request):
        name = request['TopicArn'].split(':')[-1]
        return {'Attributes': {'TopicArn': request['TopicArn'], 'Owner': ACCOUNT, 'Policy': _policy(topics[name])}}

    return {'sns:ListTopics': {'Topics': [{'TopicArn': f'arn:aws:sns:{REGION}:{ACCOUNT}:{name}'} for name in topics]},
            'sns:GetTopicAttributes': attributes}


def _queue_answers(queues):
    def attributes(request):
        name = request['QueueUrl'].split('/')[-1]
        values = {'QueueArn': f'arn:aws:sqs:{REGION}:{ACCOUNT}:{name}', 'CreatedTimestamp': '1750000000',
                  'SqsManagedSseEnabled': str(name != 'queue-plain').lower()}
        return {'Attributes': {**values, 'Policy': _policy(queues[name])} if queues[name] else values}

    return {'sqs:ListQueues': {'QueueUrls': [f'https://sqs.{REGION}.amazonaws.com/{ACCOUNT}/{name}' for name in queues]},
            'sqs:GetQueueAttributes': attributes}


def _mail_answers(identities):
    def dkim(request):
        states = {name: identities[name][0] for name in request['Identities']}
        return {'DkimAttributes': {name: {'DkimEnabled': enabled, 'DkimVerificationStatus': status}
                                   for name, (enabled, status) in states.items()}}

    def policy_names(request):
        return {'PolicyNames': ['send'] if identities[request['Identity']][1] else []}

    return {'ses:ListIdentities': {'Identities': list(identities)}, 'ses:GetIdentityDkimAttributes': dkim,
            'ses:ListIdentityPolicies': policy_names,
            'ses:GetIdentityPolicies': lambda request: {'Policies': {
                name: _policy(identities[request['Identity']][1]) for name in request['PolicyNames']}}}


def _certificate_answers(certificates):
    arns = {f'arn:aws:acm:{REGION}:{ACCOUNT}:certificate/{name}': name for name in certificates}

    def describe(request):
        name = arns[request['CertificateArn']]
        days, users, logged = certificates[name]
        return {'Certificate': {'CertificateArn': request['CertificateArn'], 'DomainName': name, 'NotAfter': days_ago(-days),
                                'InUseBy': users, 'Status': 'ISSUED' if days > 0 else 'EXPIRED', **ISSUED,
                                'Options': {'CertificateTransparencyLoggingPreference': logged}}}

    return {'acm:ListCertificates': {'CertificateSummaryList': [
        {'CertificateArn': arn, 'DomainName': name} for arn, name in arns.items()]}, 'acm:DescribeCertificate': describe}


def _stack_answers(stacks):
    listing = {name: {'StackName': name, 'StackId': f'arn:aws:cloudformation:{REGION}:{ACCOUNT}:stack/{name}/1',
                      'CreationTime': days_ago(9), 'StackStatus': 'CREATE_COMPLETE',
                      'DriftInformation': {'StackDriftStatus': 'NOT_CHECKED'}} for name in stacks}
    return {'cloudformation:ListStacks': {'StackSummaries': list(listing.values())}, 'cloudformation:GetTemplate': {
                'TemplateBody': '{"Resources": {}}'}, 'cloudformation:DescribeStacks': lambda request: {'Stacks': [
                    {**listing[request['StackName']], **stacks[request['StackName']]}]}}


def _recorder_answers():
    arn, name = f'arn:aws:config:{REGION}:{ACCOUNT}:configuration-recorder/default/1', 'default'
    return {'config:ListConfigurationRecorders': {'ConfigurationRecorderSummaries': [
                {'arn': arn, 'name': name, 'recordingScope': 'PAID'}]},
            'config:DescribeConfigurationRecorders': {'ConfigurationRecorders': [
                {'arn': arn, 'name': name, 'recordingGroup': {'allSupported': True, 'includeGlobalResourceTypes': True}}]},
            'config:DescribeConfigurationRecorderStatus': {'ConfigurationRecordersStatus': [
                {'arn': arn, 'name': name, 'recording': True, 'lastStatus': 'SUCCESS', 'lastStartTime': NOW}]}}


def _account(topics, queues, identities, certificates, stacks):
    return {**_topic_answers(topics), **_queue_answers(queues), **_mail_answers(identities),
            **_certificate_answers(certificates), **_stack_answers(stacks)}


def good():
    return {**_account(GOOD_TOPICS, GOOD_QUEUES, GOOD_MAIL, GOOD_CERTIFICATES, GOOD_STACKS), **_recorder_answers(),
            **trails.good()}


def bad():
    return _account({**GOOD_TOPICS, **BAD_TOPICS}, {**GOOD_QUEUES, **BAD_QUEUES}, {**GOOD_MAIL, **BAD_MAIL},
                    {**GOOD_CERTIFICATES, **BAD_CERTIFICATES}, {**GOOD_STACKS, **BAD_STACKS})
