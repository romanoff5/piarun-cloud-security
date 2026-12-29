"""Which users, groups and roles may use a bucket, from the permissions in IAM."""
from piarun.providers.aws.steps.walk import join_each, reported


def _uses_buckets(action):
    return action == '*' or action.startswith('s3:') and action != 's3:ListAllMyBuckets'


def _grants_by_bucket(permissions, buckets):
    """What holds for every bucket, and all that holds for those that a policy names: {(kind, …, policy): {'condition': …}}

    Most policies are for every bucket, so these grants are kept once and not for each of thousands of buckets.
    """
    everywhere, named = {}, {}

    def add(keys, allowed):
        kind, identity, resource, source, policy = keys
        if resource != '*' and not resource.startswith('arn:aws:s3:'):
            return
        bucket, grant = resource.partition('/')[0].rpartition(':')[2], (kind, identity, source, policy)
        if bucket == '*':
            for grants in (everywhere, *named.values()):
                grants[grant] = allowed
        elif bucket in buckets:  # Open question: this is the ID, so a policy with the name of a bucket is not found.
            if bucket not in named:
                named[bucket] = dict(everywhere)
            named[bucket][grant] = allowed

    def add_action(keys, kinds):
        if _uses_buckets(keys[0]):
            join_each(f'The permission {keys[0]} for buckets of', kinds, '*.Allow.*.Resource.*.*.*', add)
    join_each('The permission for buckets', permissions, 'Action.*', add_action)
    return everywhere, named


def _by_kind(grants):
    """{kind: {identity: {source: {policy: {'condition': …}}}}}"""
    kinds = {}
    for (kind, identity, source, policy), allowed in grants.items():
        sources = kinds.setdefault(kind, {}).setdefault(identity, {})
        sources.setdefault(source, {})[policy] = allowed
    return kinds


def name_identities_of_buckets(data):
    buckets = data.services['s3']['buckets']
    everywhere, named = _grants_by_bucket(data.services['iam']['permissions'], buckets)
    for_every_bucket = _by_kind(everywhere)
    for key, bucket in buckets.items():
        with reported(f'The identities that may use the bucket {key}'):
            for kind, identities in (_by_kind(named[key]) if key in named else for_every_bucket).items():
                bucket[kind] = dict(identities)
                bucket[f'{kind}_count'] = len(identities)
