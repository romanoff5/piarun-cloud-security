"""Cognito and DocumentDB: collection, normalisation without secrets, and rules on collected resources."""
import json

import pytest

from ScoutSuite.providers.aws.facade.cognito import CognitoPublicFacade
from ScoutSuite.providers.aws.facade.docdb import DocDBPublicFacade
from ScoutSuite.providers.aws.policy_actions import load_operations
from ScoutSuite.providers.aws.resources.cognito.identity_pools import IdentityPools
from ScoutSuite.providers.aws.resources.cognito.user_pools import UserPools
from ScoutSuite.providers.aws.resources.docdb.clusters import Clusters
from ScoutSuite.providers.aws.resources.docdb.snapshots import Snapshots
from tests.aws_collect import (
    ACCOUNT, REGION, check_partial, check_rule, check_unknown, collect, denied, gaps, only, regional)

POOL, IDENTITY, EXTERNAL_ID = REGION + '_demo', REGION + ':00000000-0000-0000-0000-000000000000', 'external-id-value'
STRONG = {'MinimumLength': 12, 'RequireLowercase': True, 'RequireUppercase': True, 'RequireNumbers': True,
          'RequireSymbols': True, 'TemporaryPasswordValidityDays': 7}


def password(**changes):
    return {'Policies': {'PasswordPolicy': {**STRONG, **changes}}}


def cognito(user=None, identity=None, **answers):
    """One user pool and one identity pool, unless answers say otherwise."""
    return collect('cognito', CognitoPublicFacade, {'user_pools': UserPools, 'identity_pools': IdentityPools}, {
        'ListUserPools': {'UserPools': [] if user is None else [{'Id': POOL, 'Name': 'customers'}]},
        'DescribeUserPool': {'UserPool': {
            'Id': POOL, 'Name': 'customers', **password(), 'MfaConfiguration': 'OPTIONAL', 'DeletionProtection': 'ACTIVE',
            'AdminCreateUserConfig': {'AllowAdminCreateUserOnly': True},
            'UserPoolAddOns': {'AdvancedSecurityMode': 'ENFORCED'},
            'SmsConfiguration': {'SnsCallerArn': f'arn:aws:iam::{ACCOUNT}:role/sms', 'ExternalId': EXTERNAL_ID}, **(user or {})}},
        'ListUserPoolClients': {'UserPoolClients': [{'ClientId': 'client1', 'UserPoolId': POOL, 'ClientName': 'web'}]},
        'ListIdentityPools': {'IdentityPools': [] if identity is None else [
            {'IdentityPoolId': IDENTITY, 'IdentityPoolName': 'app'}]},
        'DescribeIdentityPool': {'IdentityPoolId': IDENTITY, 'IdentityPoolName': 'app', 'AllowUnauthenticatedIdentities': False,
                                 **(identity or {})},
        'GetIdentityPoolRoles': {'IdentityPoolId': IDENTITY, 'Roles': {
            'unauthenticated': f'arn:aws:iam::{ACCOUNT}:role/guest', 'authenticated': f'arn:aws:iam::{ACCOUNT}:role/user'}},
        **answers})


def parameters(tls='enabled', audit='all'):
    return {'Parameters': [{'ParameterName': name, 'ParameterValue': value}
                           for name, value in (('tls', tls), ('audit_logs', audit)) if value]}


def docdb(cluster=None, shared=None, settings=None, **answers):
    """One cluster, and one manual snapshot if shared lists the accounts that may restore it."""
    row = {'DBClusterIdentifier': 'orders', 'DBClusterArn': 'arn:cluster', 'Engine': 'docdb', 'StorageEncrypted': True,
           'DBClusterParameterGroup': 'custom', 'EnabledCloudwatchLogsExports': ['audit', 'profiler'],
           'DeletionProtection': True, 'BackupRetentionPeriod': 7, **(cluster or {})}
    return collect('docdb', DocDBPublicFacade, {'clusters': Clusters, 'snapshots': Snapshots}, {
        'DescribeDBClusters': {'DBClusters': [] if cluster is None else [row]},
        'DescribeDBClusterParameters': parameters(**(settings or {})),
        'ListTagsForResource': {'TagList': [{'Key': 'team', 'Value': 'shop'}]},
        'DescribeDBClusterSnapshots': {'DBClusterSnapshots': [] if shared is None else [{
            'DBClusterSnapshotIdentifier': 'copy', 'DBClusterSnapshotArn': 'arn:snapshot', 'Engine': 'docdb',
            'SnapshotType': 'manual', 'StorageEncrypted': True}]},
        'DescribeDBClusterSnapshotAttributes': {'DBClusterSnapshotAttributesResult': {'DBClusterSnapshotAttributes': [
            {'AttributeName': 'restore', 'AttributeValues': shared or []}]}}, **answers})


PASSWORDLESS = {'MfaConfiguration': 'OFF', 'Policies': {
    'PasswordPolicy': STRONG, 'SignInPolicy': {'AllowedFirstAuthFactors': ['PASSWORD', 'WEB_AUTHN']}}}
CASES = {
    'cognito-user-pool-mfa-off': (
        cognito({'MfaConfiguration': 'OFF'})[0],
        [cognito({})[0], cognito({'MfaConfiguration': 'ON'})[0], cognito(PASSWORDLESS)[0]], 1),
    'cognito-user-pool-weak-password-policy': (cognito(password(MinimumLength=6))[0], [cognito({})[0]], 1),
    'cognito-user-pool-threat-protection-not-enforced': (
        cognito({'UserPoolAddOns': {'AdvancedSecurityMode': 'AUDIT'}})[0], [cognito({})[0]], 1),
    'cognito-user-pool-open-registration': (
        cognito({'AdminCreateUserConfig': {'AllowAdminCreateUserOnly': False}})[0], [cognito({})[0]], 1),
    'cognito-user-pool-deletion-protection-off': (cognito({'DeletionProtection': 'INACTIVE'})[0], [cognito({})[0]], 1),
    'cognito-identity-pool-guest-access': (
        cognito(identity={'AllowUnauthenticatedIdentities': True})[0], [cognito(identity={})[0]], 1),
    'cognito-identity-pool-classic-flow': (
        cognito(identity={'AllowClassicFlow': True})[0],
        [cognito(identity={})[0], cognito(identity={'AllowClassicFlow': False})[0]], 1),
    'docdb-cluster-not-encrypted': (docdb({'StorageEncrypted': False})[0], [docdb({})[0]], 1),
    'docdb-cluster-tls-disabled': (
        docdb({}, settings={'tls': 'disabled'})[0], [docdb({})[0], docdb({}, settings={'tls': 'tls1.2+'})[0]], 1),
    'docdb-cluster-without-audit-logs': (
        docdb({}, settings={'audit': 'none'})[0], [docdb({})[0], docdb({}, settings={'audit': 'ddl,dml_read'})[0]], 1),
    'docdb-cluster-deletion-protection-off': (docdb({'DeletionProtection': False})[0], [docdb({})[0]], 1),
    'docdb-cluster-short-backup-retention': (docdb({'BackupRetentionPeriod': 1})[0], [docdb({})[0]], 1),
    'docdb-snapshot-public': (docdb(shared=['all'])[0], [docdb(shared=[])[0], docdb(shared=['222222222222'])[0]], 1),
}
EMPTY = {'cognito': regional(user_pools={}, identity_pools={}), 'docdb': regional(clusters={}, snapshots={})}


@pytest.mark.parametrize('rule', sorted(CASES))
def test_rules(rule, tmp_path):
    service = rule.split('-')[0]
    check_rule(rule, CASES[rule], {service: EMPTY[service]}, tmp_path)


@pytest.mark.parametrize('kind,operation', [('user', 'DescribeUserPool'), ('identity', 'DescribeIdentityPool')])
def test_a_pool_that_was_not_described_is_unknown(kind, operation, tmp_path):
    services, issues = cognito(**{kind: {}, operation: denied()})
    assert gaps(issues) == {('cognito', 'denied', REGION)}
    for rule in CASES:
        if rule.startswith(f'cognito-{kind}-pool'):
            check_unknown(rule, services, tmp_path)


@pytest.mark.parametrize('operation,kept', [('ListUserPools', 'identity_pools'), ('ListIdentityPools', 'user_pools')])
def test_a_denied_list_is_a_gap_and_the_other_list_is_kept(operation, kept):
    services, issues = cognito({}, {}, **{operation: denied()})
    found = services['cognito']['regions'][REGION]
    assert gaps(issues) == {('cognito', 'denied', REGION)} and [key for key in found if found[key]] == [kept]


def test_missing_roles_or_clients_do_not_hide_the_settings():
    services, issues = cognito({}, {}, GetIdentityPoolRoles=denied(), ListUserPoolClients=denied())
    user, identity = only(services, 'cognito', 'user_pools'), only(services, 'cognito', 'identity_pools')
    assert gaps(issues) == {('cognito', 'denied', REGION)} and user['mfa_status'] == 'optional'
    assert (user['clients_status'], identity['roles_status'], identity['guest_access']) == ('failed', 'failed', 'disabled')


def test_client_secrets_are_never_requested_and_the_external_id_is_not_kept():
    assert 'cognito-idp:DescribeUserPoolClient' not in load_operations()
    services, _ = cognito({}, {})  # The harness rejects every operation without an answer, such as DescribeUserPoolClient.
    pool = only(services, 'cognito', 'user_pools')
    assert pool['clients'] == [{'id': 'client1', 'name': 'web'}] and pool['sms_role_arn'].endswith('role/sms')
    assert EXTERNAL_ID not in json.dumps(services)
    assert only(services, 'cognito', 'identity_pools')['guest_role_arn'].endswith('role/guest')


@pytest.mark.parametrize('changes,expected', [
    ({'MinimumLength': 6}, ['fewer than 8 characters allowed']), ({'RequireSymbols': False}, ['symbols not required']),
    ({'TemporaryPasswordValidityDays': 30}, ['temporary passwords valid for more than 7 days']), ({'MinimumLength': 8}, [])])
def test_password_policy_differences_are_named(changes, expected):
    assert only(cognito(password(**changes))[0], 'cognito', 'user_pools')['password_weaknesses'] == expected


def test_lambda_triggers_of_both_formats():
    pool = only(cognito({'LambdaConfig': {
        'PreSignUp': 'arn:aws:lambda:eu-west-1:111111111111:function:one', 'KMSKeyID': 'arn:aws:kms:eu-west-1:111111111111:key/1',
        'CustomSMSSender': {'LambdaVersion': 'V1_0', 'LambdaArn': 'arn:aws:lambda:eu-west-1:111111111111:function:two'}}})[0],
        'cognito', 'user_pools')
    assert {name: arn[-3:] for name, arn in pool['lambda_triggers'].items()} == {'PreSignUp': 'one', 'CustomSMSSender': 'two'}
    assert pool['kms_key_id'].endswith('key/1')


@pytest.mark.parametrize('exports,audit,expected', [
    (['audit'], 'enabled', 'enabled'), ([], 'all', 'disabled'), (['profiler'], None, 'disabled'), (['audit'], 'disabled', 'disabled'),
    (['audit'], None, 'unknown')])
def test_audit_logs_need_the_parameter_and_the_export(exports, audit, expected):
    services, _ = docdb({'EnabledCloudwatchLogsExports': exports}, settings={'audit': audit})
    assert only(services, 'docdb', 'clusters')['audit_log_status'] == expected


def test_unreadable_parameters_are_unknown_and_other_settings_are_kept(tmp_path):
    services, issues = docdb({}, DescribeDBClusterParameters=denied('AccessDenied'))
    assert gaps(issues) == {('docdb', 'denied', REGION)}
    check_unknown('docdb-cluster-tls-disabled', services, tmp_path)
    check_unknown('docdb-cluster-without-audit-logs', services, tmp_path)
    assert only(services, 'docdb', 'clusters')['encryption_status'] == 'enabled'


def test_clusters_and_snapshots_of_other_engines_are_left_to_their_service():
    other = {'DBClusterIdentifier': 'aurora', 'DBClusterArn': 'arn:aurora', 'Engine': 'aurora-mysql'}
    copy = {'DBClusterSnapshotIdentifier': 'graph', 'DBClusterSnapshotArn': 'arn:graph', 'Engine': 'neptune'}
    services, issues = docdb(DescribeDBClusters={'DBClusters': [other]},
                             DescribeDBClusterSnapshots={'DBClusterSnapshots': [copy]})
    assert not issues and services == {'docdb': EMPTY['docdb']}


def test_a_shared_parameter_group_is_read_once():
    calls = []
    row = {'DBClusterArn': 'arn:cluster', 'Engine': 'docdb', 'DBClusterParameterGroup': 'custom'}
    services, _ = docdb(
        DescribeDBClusters={'DBClusters': [{**row, 'DBClusterIdentifier': name} for name in ('one', 'two')]},
        DescribeDBClusterParameters=lambda request: calls.append(request) or parameters('disabled'))
    found = services['docdb']['regions'][REGION]['clusters']
    assert len(calls) == 1 and {item['tls_status'] for item in found.values()} == {'disabled'}
    assert found['one']['tags'] == {'team': 'shop'}


def test_snapshot_sharing(tmp_path):
    services, issues = docdb(shared=[], DescribeDBClusterSnapshotAttributes=denied('AccessDenied'))
    assert gaps(issues) == {('docdb', 'denied', REGION)}
    check_unknown('docdb-snapshot-public', services, tmp_path)
    # AWS does not allow sharing of automated snapshots, so their attributes are not requested.
    automated = {'DBClusterSnapshotIdentifier': 'rds:orders', 'DBClusterSnapshotArn': 'arn:s', 'Engine': 'docdb',
                 'SnapshotType': 'automated'}
    services, issues = docdb(DescribeDBClusterSnapshots={'DBClusterSnapshots': [automated]},
                             DescribeDBClusterSnapshotAttributes=denied())
    assert not issues and only(services, 'docdb', 'snapshots')['sharing'] == 'private'


@pytest.mark.parametrize('operation,kept', [
    ('DescribeDBClusters', 'snapshots'), ('DescribeDBClusterSnapshots', 'clusters')])
def test_a_denied_documentdb_list_is_a_gap(operation, kept):
    services, issues = docdb({}, [], **{operation: denied('AccessDenied')})
    found = services['docdb']['regions'][REGION]
    assert gaps(issues) == {('docdb', 'denied', REGION)} and [key for key in found if found[key]] == [kept]


def test_partials():
    for service, resource in (('cognito', 'user_pool'), ('cognito', 'identity_pool'), ('docdb', 'cluster'), ('docdb', 'snapshot')):
        check_partial(service, resource + 's', resource)
