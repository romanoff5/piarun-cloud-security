"""Which users, groups and roles have an IAM policy that can let them use a bucket. This does not say that they can.

A bucket gets {kind: {identity: {'policies' or 'inline_policies': {policy: {'condition': …}}}}} and the number of each kind.
"""
from piarun.providers.aws.resources.iam.permissions import KINDS, policies_of
from piarun.providers.aws.steps.bucket_statements import allows_bucket_actions, as_list, buckets_of, is_about_every_bucket
from piarun.providers.aws.steps.walk import reported

UNREAD = 'iam_policies_unread'


def name_identities_of_buckets(data):
    buckets, iam = data.services['s3']['buckets'], data.services['iam']
    names, by_name = _names_by_partition(buckets), {}
    everywhere, unread = [], 0
    for policy, source, holders in policies_of(iam):
        statements = _statements(policy) if holders else []
        unread += statements is None
        for statement in statements or ():
            grant = statement, source, holders
            if is_about_every_bucket(statement):
                everywhere.append(grant)
                continue
            for name in (name for partition, known in names.items() for name in buckets_of(statement, partition, known)):
                by_name.setdefault(name, []).append(grant)
    for_every_bucket = _by_kind(everywhere)
    for key, bucket in buckets.items():
        with reported(f'The identities that may use the bucket {key}'):
            fitting = by_name.get(bucket['name'])
            _write(bucket, _by_kind([*everywhere, *fitting]) if fitting else for_every_bucket, unread)


def _names_by_partition(buckets):
    """{partition: sorted names of buckets}. A bucket without an ARN has the partition None."""
    found = {}
    for bucket in buckets.values():
        if bucket.get('name'):
            found.setdefault(bucket['arn'].split(':')[1] if bucket.get('arn') else None, []).append(bucket['name'])
    return {partition: sorted(names) for partition, names in found.items()}


def _statements(policy):
    """The statements that allow to use buckets, or None if they are unknown. IAM left a gap if AWS refused the document."""
    if policy.get('PolicyDocument') is None:
        return None
    with reported(f'The statements for buckets of the policy {policy.get("name")}'):
        found = [statement for statement in as_list(policy['PolicyDocument']['Statement']) if allows_bucket_actions(statement)]
        for statement in found:
            buckets_of(statement, None, [])  # A statement that cannot be used is a failure of its policy, and not of a bucket.
        return found
    return None


def _by_kind(grants):
    """The condition of a policy is None if one of its statements has none."""
    kinds = {}
    for statement, (source, policy), holders in grants:
        for kind, identity in holders:
            policies = kinds.setdefault(kind, {}).setdefault(identity, {}).setdefault(source, {})
            condition = statement.get('Condition') or None
            if policy not in policies or condition is None:
                policies[policy] = {'condition': condition}
    return kinds


def _write(bucket, kinds, unread):
    for name in (*KINDS, *(f'{kind}_count' for kind in KINDS), UNREAD):
        bucket.pop(name, None)  # A saved report has them already.
    for kind, identities in kinds.items():
        bucket[kind] = dict(identities)
        bucket[f'{kind}_count'] = len(identities)
    if unread:
        bucket[UNREAD] = unread
