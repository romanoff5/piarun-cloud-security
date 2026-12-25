"""S3: one careful bucket for each kind of setting, and one bucket for each mistake."""
import json

from tests.contract.aws_account import days_ago
from tests.contract.aws_defaults import DEFAULTS


SERVICES = ('s3',)
EVERYONE = 'http://acs.amazonaws.com/groups/global/AllUsers'
ANY_ACCOUNT = 'http://acs.amazonaws.com/groups/global/AuthenticatedUsers'
PERMISSIONS = {'read': 'READ', 'read_acp': 'READ_ACP', 'write': 'WRITE', 'write_acp': 'WRITE_ACP'}
FROM_ENDPOINT = {'StringEquals': {'aws:SourceVpce': 'vpce-1'}}


def _allow(action, principal='*', **more):
    return {'Effect': 'Allow', 'Principal': principal, 'Action': action, 'Resource': 'arn:aws:s3:::any/*', **more}


# versioning, mfa, logs, tls: true unless named. grant: (group, permission) in the ACL. allow: a statement of the policy.
GOOD = {
    'careful': {},
    'own-account': {'allow': _allow('s3:GetObject', {'AWS': 'arn:aws:iam::111111111111:root'})},
    'from-endpoint': {'allow': _allow('s3:*', Condition=FROM_ENDPOINT)},
    'get-from-endpoint': {'allow': _allow('s3:GetObject', Condition=FROM_ENDPOINT)},
    'put-from-office': {'allow': _allow('s3:PutObject', Condition={'IpAddress': {'aws:SourceIp': '192.0.2.0/24'}})},
}
BAD = {
    'cleartext': {'tls': False}, 'nologs': {'logs': False}, 'nomfa': {'mfa': False},
    'noversions': {'versioning': False, 'mfa': False},
    **{f'everyone-{name}': {'grant': (EVERYONE, permission)} for name, permission in PERMISSIONS.items()},
    **{f'accounts-{name}': {'grant': (ANY_ACCOUNT, permission)} for name, permission in PERMISSIONS.items()},
    'everyone-full': {'grant': (EVERYONE, 'FULL_CONTROL')},
    'world-get': {'allow': _allow('s3:GetObject')}, 'world-list': {'allow': _allow('s3:ListBucket')},
    'world-put': {'allow': _allow(['s3:PutObject'], {'AWS': '*'})}, 'world-delete': {'allow': _allow('s3:DeleteObject')},
    'world-get-tls': {'allow': _allow('s3:GetObject', Condition={'Bool': {'aws:SecureTransport': 'true'}})},
    'world-put-range': {'allow': _allow('s3:PutObject', Condition={'IpAddress': {'aws:SourceIp': '0.0.0.0/0'}})},
    'world-star': {'allow': _allow('s3:*')}, 'world-anything': {'allow': _allow('*', {'AWS': ['*']})},
}


def _policy(name, data):
    only_tls = {'Effect': 'Deny', 'Principal': '*', 'Action': 's3:*', 'Condition': {'Bool': {'aws:SecureTransport': 'false'}},
                'Resource': [f'arn:aws:s3:::{name}', f'arn:aws:s3:::{name}/*']}
    return [only_tls] * data.get('tls', True) + ([data['allow']] if 'allow' in data else [])


def _account(buckets):
    def policy(request):
        statements = _policy(request['Bucket'], buckets[request['Bucket']])
        if not statements:
            raise DEFAULTS['s3:GetBucketPolicy']
        return {'Policy': json.dumps({'Version': '2012-10-17', 'Statement': statements})}

    def versioning(request):
        data = buckets[request['Bucket']]
        return {'Status': 'Enabled' if data.get('versioning', True) else 'Suspended',
                'MFADelete': 'Enabled' if data.get('mfa', True) else 'Disabled'}

    def logging(request):
        if not buckets[request['Bucket']].get('logs', True):
            return {}
        return {'LoggingEnabled': {'TargetBucket': 'logs', 'TargetPrefix': request['Bucket']}}

    def acl(request):
        owner = {'Grantee': {'Type': 'CanonicalUser', 'ID': 'owner'}, 'Permission': 'FULL_CONTROL'}
        group, permission = buckets[request['Bucket']].get('grant', (None, None))
        grants = [{'Grantee': {'Type': 'Group', 'URI': group}, 'Permission': permission}] if group else []
        return {'Owner': {'ID': 'owner'}, 'Grants': [owner, *grants]}

    return {'s3:ListBuckets': {'Buckets': [{'Name': name, 'CreationDate': days_ago(90)} for name in buckets]},
            's3:GetBucketPolicy': policy, 's3:GetBucketVersioning': versioning, 's3:GetBucketLogging': logging,
            's3:GetBucketAcl': acl,
            's3:GetBucketOwnershipControls': {'OwnershipControls': {'Rules': [{'ObjectOwnership': 'ObjectWriter'}]}}}


def good():
    return _account(GOOD)


def bad():
    return _account({**GOOD, **BAD})
