"""Behaviour of danger-level AWS rules on resources produced by the real collectors.

Each rule sees a vulnerable and a secure resource, an empty inventory and an inventory
whose collection failed. Resources pass through the collector that feeds the rule, so a
rule that reads a path no collector writes fails here instead of reporting a clean result.
"""

import asyncio
import copy
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest

from ScoutSuite import ERRORS_LIST
from ScoutSuite.core.processingengine import ProcessingEngine
from ScoutSuite.core.ruleset import Ruleset
from ScoutSuite.core.run_context import RunContext, get_current_run_context
from ScoutSuite.providers.aws.facade.iam import IAMFacade
from ScoutSuite.providers.aws.facade.s3 import S3Facade
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils
from ScoutSuite.providers.aws.provider import AWSProvider
from ScoutSuite.providers.aws.resources.awslambda.functions import Functions
from ScoutSuite.providers.aws.resources.cloudformation.stacks import Stacks
from ScoutSuite.providers.aws.resources.cloudtrail.trails import Trails
from ScoutSuite.providers.aws.resources.ec2.ami import AmazonMachineImages
from ScoutSuite.providers.aws.resources.ec2.securitygroups import SecurityGroups
from ScoutSuite.providers.aws.resources.ec2.snapshots import Snapshots
from ScoutSuite.providers.aws.resources.elb.load_balancers import LoadBalancers as ClassicLoadBalancers
from ScoutSuite.providers.aws.resources.elbv2.listeners import Listeners
from ScoutSuite.providers.aws.resources.elbv2.load_balancers import LoadBalancers
from ScoutSuite.providers.aws.resources.iam.credentialreports import CredentialReports
from ScoutSuite.providers.aws.resources.iam.policies import Policies
from ScoutSuite.providers.aws.resources.rds.instances import RDSInstances
from ScoutSuite.providers.aws.resources.rds.securitygroups import SecurityGroups as RDSSecurityGroups
from ScoutSuite.providers.aws.resources.rds.snapshots import Snapshots as RDSSnapshots
from ScoutSuite.providers.aws.resources.redshift.cluster_parameter_groups import ClusterParameterGroups
from ScoutSuite.providers.aws.resources.redshift.cluster_parameters import ClusterParameters
from ScoutSuite.providers.aws.resources.redshift.cluster_security_groups import ClusterSecurityGroups
from ScoutSuite.providers.aws.resources.redshift.clusters import Clusters
from ScoutSuite.providers.aws.resources.route53.domains import Domains
from ScoutSuite.providers.aws.resources.ses.identity_policies import IdentityPolicies
from ScoutSuite.providers.aws.resources.sns.topics import Topics
from ScoutSuite.providers.aws.resources.sqs.queues import Queues


ROOT = Path(__file__).resolve().parents[1]
DEFAULT = json.loads((ROOT / 'ScoutSuite/providers/aws/rules/rulesets/default.json').read_text(encoding='utf-8'))['rules']
REGION, ACCOUNT, OTHER = 'eu-west-1', '111111111111', '222222222222'
FACADE = SimpleNamespace(partition='aws', owner_id=ACCOUNT)


def evaluate(rule, services, tmp_path, collection_issue=False):
    """Run every enabled default configuration of one rule; return its findings by key."""
    name = rule + '.json'
    path = tmp_path / 'ruleset.json'
    path.write_text(json.dumps({'about': 'offline', 'rules': {
        name: [entry for entry in DEFAULT[name] if entry['enabled']]}}))
    ruleset = Ruleset(cloud_provider='aws', filename=str(path), account_id=ACCOUNT)
    provider = SimpleNamespace(services=copy.deepcopy(services), service_list=list(services))
    service = rule.split('-')[0]
    ERRORS_LIST.clear()
    context = RunContext('aws').setup()
    try:
        if collection_issue:
            context.record_collection_issue('denied', service, 'AccessDenied')
        ProcessingEngine(ruleset).run(provider)
        assert not context.errors and not ERRORS_LIST, 'The rule must evaluate without errors'
    finally:
        context.cleanup()
    return provider.services[service]['findings']


def flagged(findings):
    return {key: finding['items'] for key, finding in findings.items() if finding['items']}


def regional(**resources):
    return {'regions': {REGION: resources}}


def in_vpc(**resources):
    return regional(vpcs={'vpc-1': resources})


def aws_call(function, client, *args):
    with patch.object(AWSFacadeUtils, 'get_client', return_value=client):
        context = get_current_run_context()
        # SDK calls made inside a run context must use that context's loop.
        run = asyncio.run if context is None else context.loop.run_until_complete
        return run(function(*args))


# --- Resources, built by the collectors from synthetic SDK responses ---

def stack(role):
    raw = {'StackId': 'stack/1', 'StackName': 'demo', 'DriftInformation': {'StackDriftStatus': 'IN_SYNC'}, 'template': None,
           'description_collection_status': 'complete'}
    if role:
        raw['RoleARN'] = 'arn:aws:iam::%s:role/deploy' % ACCOUNT
    name, item = Stacks(FACADE, REGION)._parse_stack(raw)
    roles = {'AROA1': {'arn': 'arn:aws:iam::%s:role/deploy' % ACCOUNT, 'name': 'deploy'}}
    provider = SimpleNamespace(services={'iam': {'roles': roles}})
    provider._get_role_info = lambda *args: AWSProvider._get_role_info(provider, *args)
    AWSProvider.match_roles_and_cloudformation_stacks_callback(provider, item, None, None, name, None)
    return {'cloudformation': regional(stacks={'demo': item})}


def trail(**changes):
    raw = dict({'Name': 'demo', 'TrailARN': 'arn:trail', 'HomeRegion': REGION, 'S3BucketName': 'logs', 'IsLogging': True,
                'IncludeGlobalServiceEvents': True, 'IsMultiRegionTrail': False, 'LogFileValidationEnabled': True,
                'KmsKeyId': 'key-1'}, **changes)
    _, item = Trails(FACADE, REGION)._parse_trail(raw)
    return {'cloudtrail': regional(trails={'demo': item})}


def image(public):
    name, item = AmazonMachineImages(FACADE, REGION)._parse_image(
        {'ImageId': 'ami-1', 'Name': 'demo', 'OwnerId': ACCOUNT, 'Public': public})
    return {'ec2': regional(images={name: item})}


def ebs_snapshot(permissions):
    name, item = Snapshots(FACADE, REGION)._parse_snapshot(
        {'SnapshotId': 'snap-1', 'OwnerId': ACCOUNT, 'CreateVolumePermissions': permissions})
    return {'ec2': regional(snapshots={name: item})}


def security_group(port):
    rule = {'IpProtocol': 'tcp', 'FromPort': port, 'ToPort': port, 'UserIdGroupPairs': [],
            'IpRanges': [{'CidrIp': '0.0.0.0/0'}], 'Ipv6Ranges': []}
    name, item = SecurityGroups(FACADE, REGION, 'vpc-1')._parse_security_group(
        {'GroupName': 'demo', 'GroupId': 'sg-1', 'OwnerId': ACCOUNT, 'Description': '', 'IpPermissions': [rule],
         'IpPermissionsEgress': []})
    return {'ec2': in_vpc(security_groups={name: item})}


def classic_listener(protocol, port):
    _, item = ClassicLoadBalancers(FACADE, REGION, 'vpc-1')._parse_load_balancer(
        {'LoadBalancerName': 'demo', 'SecurityGroups': [], 'Instances': [],
         'ListenerDescriptions': [{'Listener': {'Protocol': protocol, 'LoadBalancerPort': port}}]})
    return {'elb': in_vpc(elbs={'demo': item})}


def load_balancer(listeners=(), attributes=()):
    _, item = LoadBalancers(FACADE, REGION, 'vpc-1')._parse_load_balancer(
        {'LoadBalancerArn': 'arn:lb', 'LoadBalancerName': 'demo', 'Type': 'application', 'attributes': list(attributes)})
    item['listeners'] = dict(Listeners(FACADE, REGION, 'arn:lb')._parse_listener(
        dict(raw, ListenerArn='arn:listener', LoadBalancerArn='arn:lb')) for raw in listeners)
    return {'elbv2': in_vpc(lbs={'demo': item})}


def drop_headers(value):
    return load_balancer(attributes=[{'Key': 'routing.http.drop_invalid_header_fields.enabled', 'Value': value}])


def http_listener(action):
    return load_balancer(listeners=[{'Port': 80, 'Protocol': 'HTTP', 'DefaultActions': [action]}])


def role(*statements):
    """``statements`` is a list of statements, or one bare statement object."""
    raw = {'RoleName': 'demo', 'AssumeRolePolicyDocument': {'Statement': list(statements)}}
    return trust(raw)


def trust(raw):
    with patch.object(AWSFacadeUtils, 'get_all_pages', AsyncMock(return_value=[raw])), \
            patch('ScoutSuite.providers.aws.facade.iam.get_and_set_concurrently', AsyncMock()):
        item, = asyncio.run(IAMFacade(Mock()).get_roles())
    return {'iam': {'roles': {'AROA1': item}}}


def assume(principal, **condition):
    return dict({'Effect': 'Allow', 'Principal': principal, 'Action': 'sts:AssumeRole'},
                **({'Condition': condition} if condition else {}))


def managed(statement, arn='arn:aws:iam::%s:policy/demo' % ACCOUNT):
    name, item = Policies(FACADE)._parse_policy(
        {'PolicyId': 'ANPA1', 'PolicyName': 'demo', 'Arn': arn, 'PolicyDocument': {'Statement': [statement]},
         'attached_to': {}})
    return {'iam': {'policies': {name: item}}}


def inline(statement):
    """The same inline policy on a group, a role and a user, matching the rule's three entity types."""
    document = {'PolicyDocument': IAMFacade(Mock())._normalize_statements({'Statement': [statement]}), 'name': 'demo'}
    return {'iam': {kind: {'ID1': {'name': 'demo', 'inline_policy_collection_status': 'complete',
                                   'inline_policies': {'p1': copy.deepcopy(document)}}}
                    for kind in ('groups', 'roles', 'users')}}


def allow(action, resource='*', **extra):
    return dict({'Effect': 'Allow', 'Action': action, 'Resource': resource}, **extra)


def root_account(virtual_mfa=False, **changes):
    raw = dict({'user': '<root_account>', 'password_enabled': 'not_supported', 'mfa_active': 'true',
                'password_last_used': 'no_information', 'password_last_changed': 'not_supported'},
               **{'access_key_%d_%s' % (number, field): value for number in (1, 2) for field, value in (
                   ('active', 'false'), ('last_used_date', 'N/A'), ('last_rotated', 'N/A'))},
               cert_1_active='false', cert_2_active='false')
    raw.update(changes)
    devices = [{'EnableDate': 'x', 'User': {'Arn': 'arn:aws:iam::%s:root' % ACCOUNT}}] if virtual_mfa else []
    facade = SimpleNamespace(partition='aws', iam=SimpleNamespace(get_virtual_mfa_devices=AsyncMock(return_value=devices)))
    _, item = asyncio.run(CredentialReports(facade)._parse_credential_reports(raw))
    return {'iam': {'credential_reports': {'root': item}}}


def days_ago(days):
    from datetime import datetime, timedelta, timezone
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def rds_instance(multi_az):
    _, item = RDSInstances(FACADE, REGION, 'vpc-1')._parse_instance({'DBInstanceIdentifier': 'demo', 'MultiAZ': multi_az})
    return {'rds': in_vpc(instances={'demo': item})}


def rds_snapshot(cluster, accounts):
    kind = 'DBClusterSnapshot' if cluster else 'DBSnapshot'
    _, item = RDSSnapshots(FACADE, REGION, 'vpc-1')._parse_snapshot(
        {kind + 'Identifier': 'demo', 'attributes_collection_status': 'complete',
         'Attributes': [{'AttributeName': 'restore', 'AttributeValues': accounts}]})
    return {'rds': in_vpc(snapshots={'demo': item})}


def rds_security_group(cidr):
    _, item = RDSSecurityGroups(FACADE, REGION)._parse_security_group(
        {'DBSecurityGroupArn': 'arn:sg', 'DBSecurityGroupName': 'demo', 'IPRanges': [{'Status': 'authorized', 'CIDRIP': cidr}]})
    return {'rds': regional(security_groups={'demo': item}, vpcs={})}


def redshift_cluster(upgrade):
    name, item = Clusters(FACADE, REGION, 'vpc-1')._parse_cluster(
        {'ClusterIdentifier': 'demo', 'AllowVersionUpgrade': upgrade})
    return {'redshift': in_vpc(clusters={name: item})}


def redshift_parameters(require_ssl, name='custom'):
    description = 'Default parameter group for redshift-1.0' if name.startswith('default.') else 'Custom'
    _, item = ClusterParameterGroups(FACADE, REGION)._parse_parameter_group(
        {'ParameterGroupName': name, 'Description': description})
    parameters = ClusterParameters(FACADE, REGION, name)
    item['parameters'] = dict([parameters._parse_parameter(
        {'ParameterName': 'require_ssl', 'ParameterValue': require_ssl, 'Source': 'user'})])
    return {'redshift': regional(parameter_groups={'group': item})}


def redshift_security_group(cidr):
    name, item = ClusterSecurityGroups(FACADE, REGION)._parse_security_group(
        {'ClusterSecurityGroupName': 'demo', 'IPRanges': [{'Status': 'authorized', 'CIDRIP': cidr}]})
    return {'redshift': regional(security_groups={name: item}, vpcs={})}


def domain(name='example.com', **changes):
    _, item = Domains(FACADE, REGION)._parse_domain(
        dict({'DomainName': name, 'AutoRenew': True, 'TransferLock': True}, **changes))
    return {'route53': regional(domains={'demo': item})}


def bucket_acl(group, permission):
    bucket = {'Name': 'demo', 'region': REGION}
    client = Mock()
    client.get_bucket_acl.return_value = {'Grants': [
        {'Grantee': {'URI': 'http://acs.amazonaws.com/groups/global/' + group}, 'Permission': permission}
        if group else {'Grantee': {'ID': 'owner'}, 'Permission': permission}]}
    aws_call(S3Facade(Mock())._get_and_set_s3_acls, client, bucket)
    return {'s3': {'buckets': {'demo': bucket}}}


def bucket_policy(statement):
    bucket = {'Name': 'demo', 'region': REGION}
    client = Mock()
    client.get_bucket_policy.return_value = {'Policy': json.dumps({'Statement': statement})}
    aws_call(S3Facade(Mock())._get_and_set_s3_bucket_policy, client, bucket)
    return {'s3': {'buckets': {'demo': bucket}}}


def identity_policy(statement):
    policies = IdentityPolicies(SimpleNamespace(partition='aws', ses=SimpleNamespace(
        get_identity_policies=AsyncMock(return_value={'p1': json.dumps({'Statement': statement})}))), REGION, 'demo')
    asyncio.run(policies.fetch_all())
    return {'ses': regional(identities={'demo': {'policies': dict(policies)}})}


def topic(statement):
    _, item = Topics(FACADE, REGION)._parse_topic(
        {'TopicArn': 'arn:aws:sns:%s:%s:demo' % (REGION, ACCOUNT),
         'attributes': {'Policy': json.dumps({'Statement': statement})}})
    return {'sns': regional(topics={'demo': item})}


def queue(statement):
    _, item = Queues(FACADE, REGION)._parse_queue(
        'https://sqs.invalid/demo', {'QueueArn': 'arn:aws:sqs:%s:%s:demo' % (REGION, ACCOUNT),
                                     'Policy': json.dumps({'Statement': statement})})
    return {'sqs': regional(queues={'demo': item})}


def public(action, **condition):
    return dict({'Effect': 'Allow', 'Principal': '*', 'Action': action, 'Resource': '*'},
                **({'Condition': condition} if condition else {}))


def private(action):
    return dict(public(action), Principal={'AWS': 'arn:aws:iam::%s:root' % ACCOUNT})


REDIRECT = {'Type': 'redirect', 'RedirectConfig': {'Protocol': 'HTTPS', 'Port': '443', 'StatusCode': 'HTTP_301'}}
FORWARD = {'Type': 'forward', 'TargetGroupArn': 'arn:tg'}
FROM_ORGANIZATION = {'StringEquals': {'aws:PrincipalOrgID': 'o-1'}}

# rule: (vulnerable resources, secure resources, number of the rule's configurations the vulnerable one must flag)
CASES = {
    'cloudformation-stack-with-role': (stack(True), [stack(False)], 1),
    'cloudtrail-no-encryption-with-kms': (trail(KmsKeyId=None), [trail()], 1),
    'cloudtrail-no-global-services-logging': (trail(IncludeGlobalServiceEvents=False), [trail()], 1),
    'cloudtrail-no-log-file-validation': (trail(LogFileValidationEnabled=False), [trail()], 1),
    'cloudtrail-no-logging': (trail(IsLogging=False), [trail()], 1),
    'ec2-ami-public': (image(True), [image(False)], 1),
    'ec2-ebs-snapshot-public': (ebs_snapshot([{'Group': 'all'}]), [ebs_snapshot([]), ebs_snapshot([{'UserId': OTHER}])], 1),
    'ec2-security-group-opens-plaintext-port': (security_group(23), [security_group(22), security_group(443)], 1),
    'elb-listener-allowing-cleartext': (classic_listener('HTTP', 80), [classic_listener('HTTPS', 443)], 1),
    'elbv2-http-request-smuggling': (drop_headers('false'), [drop_headers('true')], 1),
    'elbv2-listener-allowing-cleartext': (
        http_listener(FORWARD),
        [http_listener(REDIRECT), load_balancer(listeners=[{'Port': 443, 'Protocol': 'HTTPS', 'DefaultActions': [FORWARD]}])], 1),
    'iam-assume-role-lacks-external-id-and-mfa': (
        role(assume({'AWS': 'arn:aws:iam::%s:root' % OTHER})),
        [role(assume({'AWS': 'arn:aws:iam::%s:root' % ACCOUNT})), role(assume({'Service': 'ec2.amazonaws.com'})),
         role(assume({'AWS': 'arn:aws:iam::%s:root' % OTHER}, StringEquals={'sts:ExternalId': 'secret'})),
         role(assume({'AWS': 'arn:aws:iam::%s:root' % OTHER}, Bool={'aws:MultiFactorAuthPresent': 'true'}))], 1),
    'iam-assume-role-policy-allows-all': (
        role(assume({'AWS': '*'})),
        [role(assume({'AWS': 'arn:aws:iam::%s:root' % ACCOUNT})), role(assume({'AWS': '*'}, **FROM_ORGANIZATION))], 1),
    'iam-inline-policy-allows-NotActions': (
        inline({'Effect': 'Allow', 'NotAction': 'iam:*', 'Resource': '*'}),
        [inline(allow('s3:GetObject')), inline({'Effect': 'Deny', 'NotAction': 'iam:*', 'Resource': '*'})], 3),
    'iam-inline-policy-for-role': (
        inline(allow(['iam:PassRole', 'sts:AssumeRole'])),
        [inline(allow('s3:GetObject')), inline(allow('iam:PassRole', 'arn:aws:iam::%s:role/demo' % ACCOUNT)),
         inline(allow('iam:PassRole', Condition={'StringEquals': {'iam:PassedToService': 'ec2.amazonaws.com'}}))], 6),
    'iam-lightspin-user-action-denied-for-group': (
        managed({'Effect': 'Deny', 'Action': ['iam:CreateAccessKey'], 'Resource': ['arn:aws:iam::%s:group/ops' % ACCOUNT]}),
        [managed({'Effect': 'Deny', 'Action': ['iam:CreateAccessKey'], 'Resource': ['arn:aws:iam::%s:user/ops' % ACCOUNT]})], 1),
    'iam-managed-policy-allows-NotActions': (
        managed({'Effect': 'Allow', 'NotAction': ['iam:*'], 'Resource': ['*']}),
        [managed(allow(['s3:GetObject'])),
         managed({'Effect': 'Allow', 'NotAction': ['iam:*'], 'Resource': ['*']},
                 'arn:aws:iam::aws:policy/aws-service-role/Demo')], 1),
    'iam-managed-policy-allows-full-privileges': (
        managed(allow(['*'])), [managed(allow(['s3:*'])), managed(allow(['*'], ['arn:aws:s3:::demo']))], 1),
    'iam-managed-policy-for-role': (
        managed(allow(['iam:PassRole', 'sts:AssumeRole'])),
        [managed(allow(['iam:PassRole'], ['arn:aws:iam::%s:role/demo' % ACCOUNT])), managed(allow(['s3:GetObject']))], 2),
    'iam-root-account-no-hardware-mfa': (root_account(virtual_mfa=True), [root_account()], 1),
    'iam-root-account-used-recently': (
        root_account(password_last_used=days_ago(3)), [root_account(password_last_used=days_ago(400)), root_account()], 1),
    'iam-root-account-with-active-certs': (root_account(cert_2_active='true'), [root_account()], 1),
    'iam-root-account-with-active-keys': (root_account(access_key_2_active='true'), [root_account()], 1),
    'rds-instance-single-az': (rds_instance(False), [rds_instance(True), rds_instance(None)], 1),
    'rds-security-group-allows-all': (rds_security_group('0.0.0.0/0'), [rds_security_group('192.0.2.0/24')], 1),
    'rds-snapshot-public': (
        rds_snapshot(False, ['all']), [rds_snapshot(False, []), rds_snapshot(False, [OTHER]), rds_snapshot(True, [])], 1),
    'redshift-cluster-no-version-upgrade': (redshift_cluster(False), [redshift_cluster(True)], 1),
    'redshift-parameter-group-ssl-not-required': (
        redshift_parameters('false'), [redshift_parameters('true'), redshift_parameters('false', 'default.redshift-1.0')], 1),
    'redshift-security-group-whitelists-all': (
        redshift_security_group('0.0.0.0/0'), [redshift_security_group('192.0.2.0/24')], 1),
    'route53-domain-no-autorenew': (domain(AutoRenew=False), [domain()], 1),
    'route53-domain-no-transferlock': (domain(TransferLock=False), [domain()], 1),
    'route53-domain-transferlock-not-authorized': (domain('example.fr'), [domain()], 1),
    's3-bucket-world-acl': (bucket_acl('AllUsers', 'FULL_CONTROL'), [bucket_acl(None, 'FULL_CONTROL')], 4),
    's3-bucket-world-policy-arg': (
        bucket_policy([public(['s3:GetObject', 's3:PutObject', 's3:DeleteObject', 's3:ListBucket'])]),
        [bucket_policy([private('s3:GetObject')]), bucket_policy([dict(public('s3:GetObject'), Effect='Deny')])], 4),
    's3-bucket-world-policy-star': (
        bucket_policy([public('s3:*')]), [bucket_policy([private('s3:*')]), bucket_policy([public('s3:*', **FROM_ORGANIZATION)])], 1),
    'ses-identity-world-policy': (
        identity_policy([public('ses:*')]),
        [identity_policy([private('ses:*')]), identity_policy([public('ses:*', **FROM_ORGANIZATION)])], 2),
    'sns-topic-world-policy': (
        topic([public('SNS:*')]), [topic([private('SNS:*')]), topic([public('SNS:*', **FROM_ORGANIZATION)])], 8),
    'sqs-queue-world-policy': (
        queue([public('sqs:*')]), [queue([private('sqs:*')]), queue([public('sqs:*', **FROM_ORGANIZATION)])], 7),
}


@pytest.mark.parametrize('rule', sorted(CASES))
def test_vulnerable_resource_is_flagged(rule, tmp_path):
    vulnerable, _, expected = CASES[rule]
    findings = evaluate(rule, vulnerable, tmp_path)
    items = flagged(findings)
    assert len(items) == expected, sorted(findings)
    assert all(len(paths) == 1 and paths[0].startswith(rule.split('-')[0] + '.') for paths in items.values())
    assert all(findings[key]['checked_items'] > 0 for key in items)


@pytest.mark.parametrize('rule', sorted(CASES))
def test_secure_resource_is_evaluated_and_not_flagged(rule, tmp_path):
    for secure in CASES[rule][1]:
        findings = evaluate(rule, secure, tmp_path)
        assert flagged(findings) == {}
        # A rule that examined nothing cannot vouch for the resource.
        assert any(finding['checked_items'] for finding in findings.values())


@pytest.mark.parametrize('rule', sorted(CASES))
def test_empty_and_failed_collection_differ(rule, tmp_path):
    service = rule.split('-')[0]
    empty = evaluate(rule, {service: {}}, tmp_path)
    failed = evaluate(rule, {service: {}}, tmp_path, collection_issue=True)
    assert flagged(empty) == flagged(failed) == {}
    assert all(finding['checked_items'] == 0 for finding in empty.values())
    assert all(finding.get('assessment_status') != 'incomplete' for finding in empty.values())
    assert all(finding['assessment_status'] == 'incomplete' for finding in failed.values())


@pytest.mark.parametrize('rule,build,statement', [
    ('iam-assume-role-policy-allows-all',
     lambda statement: trust({'RoleName': 'demo', 'AssumeRolePolicyDocument': {'Statement': statement}}), assume({'AWS': '*'})),
    ('s3-bucket-world-policy-star', bucket_policy, public('s3:*')),
    ('s3-bucket-world-policy-arg', bucket_policy, public('s3:GetObject')),
    ('ses-identity-world-policy', identity_policy, public('ses:SendEmail')),
    ('sns-topic-world-policy', topic, public('SNS:Publish')),
    ('sqs-queue-world-policy', queue, public('sqs:SendMessage')),
])
def test_single_statement_object_equals_a_one_item_list(rule, build, statement, tmp_path):
    """AWS accepts and returns a bare statement object; it used to be reported as clean."""
    as_object = flagged(evaluate(rule, build(copy.deepcopy(statement)), tmp_path))
    as_list = flagged(evaluate(rule, build([copy.deepcopy(statement)]), tmp_path))
    assert as_object == as_list
    assert len(as_object) == 1


def test_lambda_execution_role_keeps_a_single_statement_object():
    facade = SimpleNamespace(awslambda=SimpleNamespace(get_role_with_managed_policies=AsyncMock(
        return_value={'policies': [{'Document': {'Statement': allow('*')}}]})))
    function = {}
    asyncio.run(Functions(facade, REGION)._add_role_information(function, 'arn:aws:iam::%s:role/demo' % ACCOUNT))
    assert function['execution_role']['policy_statements'] == [allow('*')]


def test_public_cluster_snapshot_is_flagged(tmp_path):
    assert flagged(evaluate('rds-snapshot-public', rds_snapshot(True, ['all']), tmp_path))


def test_unused_ec2_role_rule_reads_the_collected_trust_policy(tmp_path):
    services = role(assume({'Service': 'ec2.amazonaws.com'}))
    for count, expected in ((0, 1), (2, 0)):
        services['iam']['roles']['AROA1'].update(instances_count=count, instances_inventory_status='complete')
        assert len(flagged(evaluate('iam-ec2-role-without-instances', services, tmp_path))) == expected


def test_every_enabled_rule_is_named_in_a_test():
    """A new rule needs a behavioural test before it can ship enabled."""
    sources = ''.join(path.read_text(encoding='utf-8') for path in sorted((ROOT / 'tests').glob('test_*.py')))
    manifest = json.loads((ROOT / 'tests/data/rule-fixtures.json').read_text(encoding='utf-8'))
    sources += json.dumps(manifest['cases'])
    untested = [name for name, entries in DEFAULT.items()
                if any(entry['enabled'] for entry in entries) and name[:-5] not in sources]
    assert untested == []
