"""Behaviour of the remaining enabled AWS rules, on resources built by the real collectors.

Companion to test_p6b_danger_rules.py: each rule sees a vulnerable and a secure resource, an
empty inventory and a failed collection.
"""

import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest

from piarun.providers.aws.facade.iam import IAMFacade
from ScoutSuite.providers.aws.facade.s3 import S3Facade
from ScoutSuite.bridge.aws_base import AWSFacadeUtils
from ScoutSuite.providers.aws.provider import AWSProvider
from ScoutSuite.providers.aws.resources.acm.certificates import Certificates
from piarun.providers.aws.resources.cloudfront.distributions import Distributions
from piarun.providers.aws.resources.cloudfront.origins import origin_protocol_policies
from ScoutSuite.providers.aws.resources.cloudtrail.base import CloudTrail
from ScoutSuite.providers.aws.resources.cloudtrail.trails import Trails
from ScoutSuite.providers.aws.resources.cloudwatch.alarms import Alarms
from ScoutSuite.providers.aws.resources.ec2.networkinterfaces import NetworkInterfaces
from ScoutSuite.providers.aws.resources.ec2.regional_settings import RegionalSettings
from ScoutSuite.providers.aws.resources.ec2.securitygroups import SecurityGroups
from ScoutSuite.providers.aws.resources.ec2.snapshots import Snapshots
from ScoutSuite.providers.aws.resources.ec2.volumes import Volumes
from ScoutSuite.providers.aws.resources.elb.load_balancers import LoadBalancers as ClassicLoadBalancers
from piarun.providers.aws.resources.iam.groups import Groups
from piarun.providers.aws.resources.iam.passwordpolicy import PasswordPolicy
from piarun.providers.aws.resources.iam.policies import Policies
from piarun.providers.aws.resources.iam.users import Users
from ScoutSuite.providers.aws.resources.rds.instances import RDSInstances
from ScoutSuite.providers.aws.resources.redshift.cluster_parameter_groups import ClusterParameterGroups
from ScoutSuite.providers.aws.resources.redshift.cluster_parameters import ClusterParameters
from ScoutSuite.providers.aws.resources.redshift.clusters import Clusters
from ScoutSuite.providers.aws.resources.ses.identities import Identities
from ScoutSuite.providers.aws.resources.sqs.queues import Queues
from ScoutSuite.providers.aws.resources.vpc.flow_logs import FlowLogs
from ScoutSuite.providers.aws.resources.vpc.network_acls import NetworkACLs
from ScoutSuite.providers.aws.resources.vpc.peering_connections import PeeringConnections
from ScoutSuite.providers.aws.resources.vpc.subnets import Subnets
from tests.rule_runs import nothing_of
from tests.test_p6b_danger_rules import (
    ACCOUNT, FACADE, REGION, assume, aws_call, evaluate, flagged, in_vpc, load_balancer, regional, role, root_account)


NOW = datetime.now(timezone.utc)


def certificate(preference):
    _, item = Certificates(FACADE, REGION)._parse_certificate(
        {'CertificateArn': 'arn:cert', 'DomainName': 'example.com', 'Type': 'AMAZON_ISSUED',
         'Options': {'CertificateTransparencyLoggingPreference': preference}})
    return {'acm': regional(certificates={'demo': item})}


def distribution(minimum='TLSv1.2_2021', default=False, origin='https-only', origin_id='origin'):
    viewer = {'CloudFrontDefaultCertificate': default, 'MinimumProtocolVersion': minimum}
    config = {'CustomOriginConfig': {'OriginProtocolPolicy': origin}} if origin else {'S3OriginConfig': {}}
    name, item = Distributions(FACADE)._parse_distributions(
        {'Id': 'demo', 'ViewerCertificate': viewer, 'Origins': {'Quantity': 1, 'Items': [dict(config, Id=origin_id)]}})
    return {'cloudfront': {'distributions': {name: item}}}


def trails(count=1, delivered=None):
    service = CloudTrail(SimpleNamespace(cloudtrail=SimpleNamespace()))
    items = {}
    for number in range(count):
        _, items[f't{number}'] = Trails(FACADE, REGION)._parse_trail(
            {'Name': f't{number}', 'TrailARN': f'arn:t{number}', 'HomeRegion': REGION, 'S3BucketName': 'logs',
             'IncludeGlobalServiceEvents': True, 'IsLogging': True, 'LatestCloudWatchLogsDeliveryTime': delivered})
    service['regions'] = {REGION: {'trails': items}}
    asyncio.run(service.finalize())
    return {'cloudtrail': dict(service)}


def alarm(actions):
    _, item = Alarms(FACADE, REGION)._parse_alarm({'AlarmArn': 'arn:alarm', 'AlarmName': 'demo', 'AlarmActions': actions})
    return {'cloudwatch': regional(alarms={'demo': item})}


def raw_group(name='demo', protocol='tcp', port=443, cidr='192.0.2.0/24'):
    rule = {'IpProtocol': protocol, 'FromPort': port, 'ToPort': port, 'UserIdGroupPairs': [],
            'IpRanges': [{'CidrIp': cidr}], 'Ipv6Ranges': []}
    return {'GroupName': name, 'GroupId': 'sg-1', 'OwnerId': ACCOUNT, 'Description': '', 'IpPermissions': [rule],
            'IpPermissionsEgress': []}


def group(used=False, **options):
    _, item = SecurityGroups(FACADE, REGION, 'vpc-1')._parse_security_group(raw_group(**options))
    item['usage_inventory_status'] = 'complete'  # Set by Ec2Vpcs.
    services = {'ec2': in_vpc(security_groups={'sg-1': item})}
    if used:
        name, interface = NetworkInterfaces(FACADE, REGION, 'vpc-1')._parse_network_interface(
            {'NetworkInterfaceId': 'eni-1', 'OwnerId': ACCOUNT, 'Groups': [{'GroupId': 'sg-1'}]})
        services['ec2']['regions'][REGION]['vpcs']['vpc-1']['network_interfaces'] = {name: interface}
        provider = SimpleNamespace(services=services, service_list=['ec2'])
        AWSProvider.match_security_groups_and_resources_callback(
            provider, interface, None, ['services', 'ec2', 'regions', REGION, 'vpcs', 'vpc-1', 'network_interfaces'], name,
            {'sg_list_attribute_name': ['Groups'], 'sg_id_attribute_name': 'GroupId'})
    return services


def classic_logs(enabled):
    _, item = ClassicLoadBalancers(FACADE, REGION, 'vpc-1')._parse_load_balancer(
        {'LoadBalancerName': 'demo', 'SecurityGroups': [], 'Instances': [], 'ListenerDescriptions': [],
         'attributes': {'AccessLog': {'Enabled': enabled}}})
    return {'elb': in_vpc(elbs={'demo': item})}


def deletion_protection(value):
    return load_balancer(attributes=[{'Key': 'deletion_protection.enabled', 'Value': value}])


def inline_policies(names):
    """Fetch inline policies for a group, a role and a user through the facade."""
    services = {'iam': {}}
    for kind in ('group', 'role', 'user'):
        resource = {kind.title() + 'Name': 'demo', 'name': 'demo'}
        client = Mock()
        getattr(client, f'list_{kind}_policies').return_value = {'PolicyNames': names}
        getattr(client, f'get_{kind}_policy').return_value = {
            'PolicyDocument': {'Statement': [{'Effect': 'Allow', 'Action': 's3:GetObject', 'Resource': '*'}]}}
        aws_call(IAMFacade(Mock())._add_inline_policies, client, resource, kind)
        services['iam'][kind + 's'] = {'ID1': resource}
    return services


def iam_group(users):
    _, item = Groups(FACADE)._parse_group({'GroupId': 'G1', 'GroupName': 'demo', 'Arn': 'arn:g', 'Users': users})
    return {'iam': {'groups': {'G1': item}}}


def managed_policy(attached_to):
    _, item = Policies(FACADE)._parse_policy(
        {'PolicyId': 'P1', 'PolicyName': 'demo', 'Arn': 'arn:aws:iam::1:policy/demo', 'PolicyDocument': {},
         'attached_to': attached_to})
    return {'iam': {'policies': {'P1': item}}}


def user(keys, password=False, created=None, mfa=()):
    raw = {'UserId': 'U1', 'UserName': 'demo', 'Arn': 'arn:u', 'tags': {'Tags': []}, 'MFADevices': list(mfa),
           'login_profile_collection_status': 'complete'}
    if keys is not None:
        raw['AccessKeys'] = [{'AccessKeyId': f'k{index}', 'Status': status, 'CreateDate': created or NOW} for index, status in enumerate(keys)]
    if password:
        raw['LoginProfile'] = {'UserName': 'demo'}
    _, item = Users(FACADE)._parse_user(raw)
    return {'iam': {'users': {'U1': item}}}


def cluster(**changes):
    name, item = Clusters(FACADE, REGION, 'vpc-1')._parse_cluster(
        dict({'ClusterIdentifier': 'demo', 'Encrypted': True, 'PubliclyAccessible': False}, **changes))
    return {'redshift': in_vpc(clusters={name: item})}


def activity_logging(value):
    _, item = ClusterParameterGroups(FACADE, REGION)._parse_parameter_group(
        {'ParameterGroupName': 'custom', 'Description': 'Custom'})
    item['parameters'] = dict([ClusterParameters(FACADE, REGION, 'custom')._parse_parameter(
        {'ParameterName': 'enable_user_activity_logging', 'ParameterValue': value, 'Source': 'user'})])
    return {'redshift': regional(parameter_groups={'group': item})}


def bucket(method, response):
    item = {'Name': 'demo', 'region': REGION}
    client = Mock()
    getattr(client, f'get_bucket_{method}').return_value = response
    aws_call(getattr(S3Facade(Mock()), f'_get_and_set_s3_bucket_{method}'), client, item)
    return {'s3': {'buckets': {'demo': item}}}


def identity(enabled, status):
    _, item = Identities(FACADE, REGION)._parse_identity(
        ('example.com', {'DkimEnabled': enabled, 'DkimVerificationStatus': status}))
    return {'ses': regional(identities={'demo': item})}


def queue(**attributes):
    _, item = Queues(FACADE, REGION)._parse_queue('https://sqs.invalid/demo', dict(attributes, QueueArn='arn:aws:sqs:r:1:demo'))
    return {'sqs': regional(queues={'demo': item})}


def acl_entry(number, action, egress):
    return {'RuleNumber': number, 'RuleAction': action, 'Egress': egress, 'CidrBlock': '0.0.0.0/0', 'Protocol': '-1'}


def network(allow=(100,), is_default=False, associated=True, flow_log=False, known_acl=True, reverse=False):
    """One VPC with a network ACL and a subnet, linked by the real preprocessing callbacks."""
    entries = [acl_entry(number, 'allow', egress) for number in allow for egress in (False, True)]
    entries += [acl_entry(32767, 'deny', egress) for egress in (False, True)]
    acl_id, acl = NetworkACLs(FACADE, REGION, 'vpc-1')._parse_network_acl(
        {'NetworkAclId': 'acl-1', 'IsDefault': is_default, 'Entries': entries[::-1] if reverse else entries,
         'Associations': [{'SubnetId': 'subnet-1'}] if associated else []})
    subnet_id, subnet = Subnets(FACADE, REGION, 'vpc-1')._parse_subnet(
        {'SubnetId': 'subnet-1', 'SubnetArn': 'arn:subnet', 'Ipv6CidrBlockAssociationSet': [],
         'flow_logs_inventory_status': 'complete'})
    vpc = {'network_acls': {acl_id: acl} if known_acl else {}, 'subnets': {subnet_id: subnet}}
    services = {'vpc': regional(vpcs={'vpc-1': vpc})}
    provider = SimpleNamespace(
        services=services, _process_network_acls_check_for_allow_all=AWSProvider._process_network_acls_check_for_allow_all,
        _process_network_acls_check_for_aws_default=AWSProvider._process_network_acls_check_for_aws_default)
    path = ['services', 'vpc', 'regions', REGION, 'vpcs', 'vpc-1', 'network_acls']
    if known_acl:
        AWSProvider.match_network_acls_and_subnets_callback(provider, acl, None, path, acl_id, {})
        AWSProvider.process_network_acls_callback(provider, acl, None, path, acl_id, {})
    if flow_log:
        log_id, log = FlowLogs(FACADE, REGION)._parse_log({'FlowLogId': 'fl-1', 'ResourceId': 'vpc-1'})
        AWSProvider.sort_vpc_flow_logs_callback(
            provider, log, None, ['services', 'vpc', 'regions', REGION, 'flow_logs'], log_id, {})
    return services


def peering():
    name, item = PeeringConnections(FACADE, REGION)._parse_peering_connections({'VpcPeeringConnectionId': 'pcx-1'})
    return {'vpc': regional(peering_connections={name: item})}


def security_group(name='demo', cidr='192.0.2.0/24', to_self=False, protocol='tcp', ports=(443, 443), used=False):
    raw = raw_group(name, protocol, None, cidr)
    raw['IpPermissions'][0].update({'FromPort': ports[0], 'ToPort': ports[1]})
    if to_self:
        raw['IpPermissions'][0].update({'IpRanges': [], 'UserIdGroupPairs': [{'GroupId': 'sg-1', 'UserId': ACCOUNT}]})
    raw['IpPermissionsEgress'] = [{'IpProtocol': '-1', 'UserIdGroupPairs': [], 'IpRanges': [{'CidrIp': '0.0.0.0/0'}],
                                   'Ipv6Ranges': []}]
    _, item = SecurityGroups(FACADE, REGION, 'vpc-1')._parse_security_group(raw)
    if used:
        item['used_by'] = {'ec2': {'resource_type': {'network_interfaces': ['eni-1']}}}
    return {'ec2': in_vpc(security_groups={'sg-1': item})}


def volume(encrypted):
    _, item = Volumes(FACADE, REGION)._parse_volume({'VolumeId': 'vol-1', 'Encrypted': encrypted})
    return {'ec2': regional(volumes={'vol-1': item})}


def ebs_snapshot(encrypted):
    _, item = Snapshots(FACADE, REGION)._parse_snapshot(
        {'SnapshotId': 'snap-1', 'Encrypted': encrypted, 'CreateVolumePermissions': []})
    return {'ec2': regional(snapshots={'snap-1': item})}


def regional_settings(enabled):
    facade = SimpleNamespace(partition='aws', ec2=SimpleNamespace(
        get_ebs_encryption=AsyncMock(return_value={'EbsEncryptionByDefault': enabled}),
        get_ebs_default_encryption_key=AsyncMock(return_value={'KmsKeyId': 'alias/aws/ebs'}),
        get_instance_metadata_defaults=AsyncMock(return_value=None)))
    settings = RegionalSettings(facade, REGION)
    asyncio.run(settings.fetch_all())
    return {'ec2': regional(regional_settings=dict(settings))}


def access_logs(value):
    return load_balancer(attributes=[{'Key': 'access_logs.s3.enabled', 'Value': value}])


def ec2_role(instances):
    services = role(assume({'Service': 'ec2.amazonaws.com'}))
    services['iam']['roles']['AROA1'].update(instances_count=instances, instances_inventory_status='complete')
    return services


def password_policy(response):
    """Fetch the policy through the facade; an exception stands for the SDK error."""
    client = Mock()
    client.get_account_password_policy = Mock(
        **({'side_effect': response} if isinstance(response, Exception) else {'return_value': {'PasswordPolicy': response}}))
    resource = PasswordPolicy(SimpleNamespace(iam=IAMFacade(Mock())))
    aws_call(resource.fetch_all, client)
    return {'iam': {'password_policy': dict(resource)}}


def rds_instance(**changes):
    _, item = RDSInstances(FACADE, REGION, 'vpc-1')._parse_instance(dict(
        {'DBInstanceIdentifier': 'demo', 'Engine': 'mysql', 'BackupRetentionPeriod': 30, 'AutoMinorVersionUpgrade': True,
         'PubliclyAccessible': False, 'StorageEncrypted': True}, **changes))
    return {'rds': in_vpc(instances={'demo': item})}


def trail_inventory(count, status='complete'):
    return {'cloudtrail': regional(trails={}, trails_count=count, trails_inventory_status=status)}


def advanced(kind, regional_scope=True, **fields):
    if 'public_policy_review' in fields:
        fields.update(policy_public=fields['public_policy_review'], policy_status='verified')
    else:
        fields.update(Permission='READWRITE', GrantScope='s3://' if fields['broad_write_review'] else 's3://demo/')
    items = {kind: {'demo': fields}}
    return {'s3': {'advanced': {'regions': {REGION: items}} if regional_scope else items}}


def status(service, kind, regional_scope=True, **fields):
    items = {kind: {'demo': fields}}
    return {service: regional(**items) if regional_scope else items}


SSE = {'KmsMasterKeyId': 'alias/demo'}
OLD = NOW - timedelta(days=400)
STORED = {'LoggingEnabled': {'TargetBucket': 'logs', 'TargetPrefix': ''}}

# rule: (vulnerable resources, secure resources, number of the rule's configurations the vulnerable one must flag)
CASES = {
    'acm-certificate-with-transparency-logging-disabled': (certificate('DISABLED'), [certificate('ENABLED')], 1),
    'cloudfront-distribution-cleartext-origin': (
        distribution(origin='http-only'),
        [distribution(), distribution(origin=None), distribution(origin_id='http-only-by-name')], 1),
    'cloudfront-distribution-insecure-origin': (
        distribution('TLSv1'), [distribution(), distribution('TLSv1.2_2025'), distribution('TLSv1.3_2025')], 1),
    'cloudfront-distribution-insufficient-viewer-security': (distribution('TLSv1', default=True), [distribution()], 1),
    'cloudtrail-duplicated-global-services-logging': (trails(2), [trails(1)], 1),
    'cloudtrail-no-cloudwatch-integration': (trails(), [trails(delivered=NOW - timedelta(hours=1))], 1),
    'cloudwatch-alarm-without-actions': (alarm([]), [alarm(['arn:topic'])], 1),
    'config-recorder-not-configured': (
        {'config': regional(recorders={}, recorders_count=0, recorders_inventory_status='complete')},
        [{'config': regional(recorders={'r': {}}, recorders_count=1, recorders_inventory_status=status)}
         for status in ('complete', 'partial')], 1),
    'ec2-security-group-opens-icmp-to-all': (
        group(protocol='icmp', port=-1, cidr='0.0.0.0/0'),
        [group(protocol='icmp', port=-1), group(cidr='0.0.0.0/0')], 1),
    'ec2-unused-security-group': (group(), [group(used=True), group(name='default')], 1),
    'elb-no-access-logs': (classic_logs(False), [classic_logs(True)], 1),
    'elbv2-no-deletion-protection': (deletion_protection('false'), [deletion_protection('true')], 1),
    'iam-group-with-inline-policies': (inline_policies(['p']), [inline_policies([])], 1),
    'iam-role-with-inline-policies': (inline_policies(['p']), [inline_policies([])], 1),
    'iam-user-with-policies': (inline_policies(['p']), [inline_policies([])], 1),
    'iam-group-with-no-users': (iam_group([]), [iam_group([{'UserName': 'demo'}])], 1),
    'iam-managed-policy-no-attachments': (
        managed_policy({}), [managed_policy({'roles': [{'name': 'demo', 'id': 'R1'}]})], 1),
    'iam-user-with-multiple-access-keys': (
        user(['Active', 'Active']), [user(['Active', 'Inactive']), user(['Active']), user([]), user(None)], 1),
    'iam-user-with-password-and-key': (
        user(['Active'], password=True), [user(['Active']), user([], password=True), user(None, password=True)], 1),
    'redshift-cluster-database-not-encrypted': (cluster(Encrypted=False), [cluster()], 1),
    'redshift-cluster-publicly-accessible': (cluster(PubliclyAccessible=True), [cluster()], 1),
    'redshift-parameter-group-logging-disabled': (activity_logging('false'), [activity_logging('true')], 1),
    's3-bucket-no-logging': (bucket('logging', {}), [bucket('logging', STORED)], 1),
    's3-bucket-no-mfa-delete': (
        bucket('versioning', {'Status': 'Enabled'}), [bucket('versioning', {'Status': 'Enabled', 'MFADelete': 'Enabled'})], 1),
    's3-bucket-no-versioning': (bucket('versioning', {}), [bucket('versioning', {'Status': 'Enabled'})], 1),
    'ses-identity-dkim-not-enabled': (identity(False, 'NotStarted'), [identity(True, 'Success')], 1),
    'ses-identity-dkim-not-verified': (identity(True, 'Pending'), [identity(True, 'Success')], 1),
    'sqs-queue-server-side-encryption-disabled': (
        queue(SqsManagedSseEnabled='false'),
        [queue(SqsManagedSseEnabled='true'), queue(SqsManagedSseEnabled='false', **SSE)], 1),
    'vpc-custom-network-acls-allow-all': (network([90, 100]), [network([]), network()], 2),
    'vpc-default-network-acls-allow-all': (network(), [network([]), network([90, 100])], 2),
    'vpc-network-acl-not-used': (network(associated=False), [network(), network(is_default=True, associated=False)], 1),
    'vpc-subnet-with-bad-acls': (network(), [network([]), network(known_acl=False)], 2),
    'vpc-subnet-without-flow-log': (network(), [network(flow_log=True)], 1),
    's3-access-point-policy-public-review': (
        advanced('access_points', public_policy_review=True), [advanced('access_points', public_policy_review=False)], 1),
    's3-directory-access-point-policy-public-review': (
        advanced('directory_access_points', public_policy_review=True),
        [advanced('directory_access_points', public_policy_review=False)], 1),
    's3-mrap-policy-public-review': (
        advanced('multi_region_access_points', False, public_policy_review=True),
        [advanced('multi_region_access_points', False, public_policy_review=False)], 1),
    's3-access-grants-broad-write-review': (
        advanced('access_grants', broad_write_review=True), [advanced('access_grants', broad_write_review=False)], 1),
    'eks-control-plane-audit-logging-disabled': (
        status('eks', 'clusters', audit_logging_disabled=True), [status('eks', 'clusters', audit_logging_disabled=False)], 1),
    'iam-p5d-eks-role-identity': (
        status('iam', 'roles', False, p5d_eks_identity_status='candidate'),
        [status('iam', 'roles', False, p5d_eks_identity_status='not_applicable')], 1),
    'eks-p5d-workload-identity': (
        status('eks', 'clusters', p5d_workload_identity_status='candidate'),
        [status('eks', 'clusters', p5d_workload_identity_status='not_applicable')], 1),
    's3-p5d-cross-account-bucket': (
        status('s3', 'buckets', False, p5d_cross_account_status='candidate'),
        [status('s3', 'buckets', False, p5d_cross_account_status='not_applicable')], 1),
    'kms-p5d-cross-account-key': (
        status('kms', 'keys', p5d_cross_account_status='candidate'),
        [status('kms', 'keys', p5d_cross_account_status='not_applicable')], 1),
    'awslambda-p5d-external-privileged-invoke-review': (
        status('awslambda', 'functions', p5d_resource_policy_review='review'),
        [status('awslambda', 'functions', p5d_resource_policy_review='not_applicable')], 1),
    'cloudtrail-not-configured': (trail_inventory(0), [trail_inventory(1)], 1),
    'ec2-default-security-group-in-use': (
        security_group('default', to_self=True, protocol='-1', used=True),
        [security_group('default', to_self=True, protocol='-1'), security_group(used=True)], 1),
    'ec2-default-security-group-with-rules': (
        security_group('default', to_self=True, protocol='-1'), [security_group(to_self=True, protocol='-1')], 1),
    'ec2-ebs-default-encryption-disabled': (regional_settings(False), [regional_settings(True)], 1),
    'ec2-ebs-snapshot-not-encrypted': (ebs_snapshot(False), [ebs_snapshot(True)], 1),
    'ec2-ebs-volume-not-encrypted': (volume(False), [volume(True)], 1),
    'ec2-security-group-opens-all-ports': (security_group(protocol='-1'), [security_group()], 1),
    'ec2-security-group-opens-all-ports-to-all': (
        security_group(protocol='-1', cidr='0.0.0.0/0'), [security_group(protocol='-1'), security_group(cidr='0.0.0.0/0')], 1),
    'ec2-security-group-opens-all-ports-to-self': (
        security_group(protocol='-1', to_self=True), [security_group(to_self=True)], 1),
    'ec2-security-group-opens-known-port-to-all': (
        security_group(cidr='0.0.0.0/0', ports=(22, 22)), [security_group(ports=(22, 22)), security_group(cidr='0.0.0.0/0')], 1),
    'ec2-security-group-opens-port-range': (security_group(ports=(10, 900)), [security_group()], 1),
    'ec2-security-group-opens-port-to-all': (
        security_group(cidr='0.0.0.0/0', ports=(8080, 8080)), [security_group(ports=(8080, 8080))], 1),
    'ec2-security-group-whitelists-aws': (security_group(cidr='3.5.140.0/22'), [security_group()], 1),
    'elbv2-no-access-logs': (access_logs('false'), [access_logs('true')], 1),
    'iam-ec2-role-without-instances': (ec2_role(0), [ec2_role(2), role(assume({'Service': 'ec2.amazonaws.com'}))], 1),
    'iam-password-policy-expiration-threshold': (
        password_policy({'MaxPasswordAge': 365}), [password_policy({'MaxPasswordAge': 90})], 1),
    'iam-password-policy-minimum-length': (
        password_policy({'MinimumPasswordLength': 8}), [password_policy({'MinimumPasswordLength': 14})], 1),
    'iam-password-policy-no-expiration': (
        password_policy({'ExpirePasswords': False}), [password_policy({'MaxPasswordAge': 90})], 1),
    'iam-password-policy-reuse-enabled': (password_policy({}), [password_policy({'PasswordReusePrevention': 24})], 1),
    'iam-root-account-no-mfa': (root_account(mfa_active='false'), [root_account()], 1),
    'iam-unused-credentials-not-disabled': (
        root_account(user='demo', mfa_active='false', password_enabled='true', password_last_used=OLD.isoformat()),
        [root_account(user='demo', mfa_active='false', password_enabled='true', password_last_used=NOW.isoformat())], 1),
    'iam-user-no-key-rotation': (user(['Active', 'Inactive'], created=OLD), [user(['Active', 'Inactive'])], 2),
    'iam-user-without-mfa': (user([], password=True), [user([], password=True, mfa=[{'SerialNumber': 'x'}]), user([])], 1),
    'rds-instance-backup-disabled': (rds_instance(BackupRetentionPeriod=0), [rds_instance()], 1),
    'rds-instance-no-minor-upgrade': (rds_instance(AutoMinorVersionUpgrade=False), [rds_instance()], 1),
    'rds-instance-publicly-accessible': (rds_instance(PubliclyAccessible=True), [rds_instance()], 1),
    'rds-instance-short-backup-retention-period': (rds_instance(BackupRetentionPeriod=7), [rds_instance()], 1),
    'rds-instance-storage-not-encrypted': (rds_instance(StorageEncrypted=False), [rds_instance()], 1),
}


@pytest.mark.parametrize('rule', sorted(CASES))
def test_vulnerable_resource_is_flagged(rule, tmp_path):
    vulnerable, _, expected = CASES[rule]
    findings = evaluate(rule, vulnerable, tmp_path)
    items = flagged(findings)
    assert len(items) == expected, findings
    assert all(findings[key]['checked_items'] > 0 for key in items)


@pytest.mark.parametrize('rule', sorted(CASES))
def test_secure_resource_is_evaluated_and_not_flagged(rule, tmp_path):
    for secure in CASES[rule][1]:
        findings = evaluate(rule, secure, tmp_path)
        assert flagged(findings) == {}
        assert any(finding['checked_items'] for finding in findings.values())


@pytest.mark.parametrize('rule', sorted(CASES))
def test_empty_and_failed_collection_differ(rule, tmp_path):
    service = rule.split('-')[0]
    empty = evaluate(rule, nothing_of(rule), tmp_path) if nothing_of(rule) else {}
    failed = evaluate(rule, {service: {}}, tmp_path, collection_issue=True)
    assert flagged(empty) == flagged(failed) == {}
    assert all(finding.get('assessment_status') != 'incomplete' for finding in empty.values())
    assert all(finding['assessment_status'] == 'incomplete' for finding in failed.values())


def test_network_acl_rules_apply_in_numeric_order_live_and_from_a_saved_report(tmp_path):
    """A saved report has string rule numbers; AWS does not promise an order."""
    import json
    for services in (network(reverse=True), json.loads(json.dumps(network()))):
        acl = services['vpc']['regions'][REGION]['vpcs']['vpc-1']['network_acls']['acl-1']
        AWSProvider._process_network_acls_check_for_allow_all(acl, 'ingress')
        AWSProvider._process_network_acls_check_for_aws_default(acl, 'ingress')
        assert acl['use_default_ingress_rules'] is True
        assert len(flagged(evaluate('vpc-default-network-acls-allow-all', services, tmp_path))) == 2


def test_an_earlier_deny_still_hides_a_later_allow_all():
    acl = {'rules': {'ingress': {200: {'RuleAction': 'allow', 'CidrBlock': '0.0.0.0/0', 'port_range': '1-65535',
                                       'protocol': 'ALL'},
                                 50: {'RuleAction': 'deny'}}}}
    AWSProvider._process_network_acls_check_for_allow_all(acl, 'ingress')
    assert acl['allow_all_ingress_traffic'] == 0


def test_missing_origins_are_unknown_not_an_empty_list():
    assert [origin_protocol_policies(origins) for origins in (None, {'Quantity': 0, 'Items': []})] == [None, []]
