"""X-20: which policies give a role the right to read the objects of any bucket.

Wildcards can stand anywhere in an action, and a "?" is one character.
https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_action.html
https://docs.aws.amazon.com/service-authorization/latest/reference/list_amazons3.html
"""
import pytest

from ScoutSuite.providers.aws.resources.iam.p3d_s3_grants import annotate_instance_s3_grants
from tests.test_p3d_security_gap_closure import _iam_inventory, actual

RULE = 'ec2-running-instance-role-broad-s3-read-candidate.json'
READS = ['*', 's3:*', 's3:Get*', 's3:List*', 's3:G*', 's3:L*', 's3:*Object', 's3:?et*', 's3:Get?bject', 'S3:GETOBJECT', '*:*',
         's3:GetObject', 's3:GetObjectVersion', 's3:GetObjectV*', 's3:ListBucket', 's3:ListBucketVersions', 's*:GetO*']
READS_NOTHING = ['s3:GetBucketLocation', 's3:GetBucket*', 's3:GetObjectTagging', 's3:GetLifecycleConfiguration', 's3:ListAllMyBuckets',
                 's3:ListAllMy*', 's3:ListAccessPoints', 's3:Put*', 's3:P*Object', 's3:DeleteObject', 'ec2:*', 's3:Get', 's3:[Gg]*',
                 's3:']
ANY_BUCKET = ['*', 'arn:aws:s3:::*', 'arn:aws:s3:::*/*', 'arn:aws:s3:::*-logs', 'arn:aws-cn:s3:::*', 'arn:aws-us-gov:s3:::*/*',
              'arn:aws:s3:*', 'arn:*:s3:::*', 'arn:aws:s3:::?*', 'arn:aws:s3*', 'arn:aws:s3:::**']
SOME_BUCKET = ['arn:aws:s3:::reports', 'arn:aws:s3:::reports/*', 'arn:aws:s3:::reports-*', 'arn:*:s3:::reports/*',
               'arn:aws:dynamodb:*', 'arn:*:dynamodb:::*', 'arn:aws:s3:::r?ports/*', '']


def status(action, resource, effect='Allow', condition=None):
    services, instance = _iam_inventory((action,), resource, condition)
    services['iam']['policies']['POL-SYNTH']['PolicyDocument']['Statement'][0]['Effect'] = effect
    annotate_instance_s3_grants(services, ('ec2', 'iam'))
    found = instance['s3_wildcard_read_status']
    flagged, counts = actual(RULE, services)
    assert (len(flagged), counts['unknown']) == (int(found == 'broad_grant_candidate'), int(found == 'unknown'))
    assert [(row['action'], row['resource']) for row in instance['s3_wildcard_read_evidence']] == (
        [(action, resource)] if flagged else [])
    return found


@pytest.mark.parametrize('action', READS)
def test_an_action_that_reads_objects(action):
    assert status(action, '*') == 'broad_grant_candidate'
    assert status(action, 'arn:aws:s3:::reports/*') == 'no_broad_grant_observed'
    assert status(action, '*', 'Deny') == status(action, '*', condition={'Bool': {'aws:SecureTransport': 'true'}}) == 'unknown'


@pytest.mark.parametrize('action', READS_NOTHING)
def test_an_action_that_reads_no_objects(action):
    assert status(action, '*') == status(action, '*', 'Deny') == 'no_broad_grant_observed'


@pytest.mark.parametrize('resource, any_bucket', [(r, True) for r in ANY_BUCKET] + [(r, False) for r in SOME_BUCKET])
def test_a_resource_that_is_any_bucket(resource, any_bucket):
    assert status('s3:GetObject', resource) == ('broad_grant_candidate' if any_bucket else 'no_broad_grant_observed')
