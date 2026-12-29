"""Which users, groups and roles may use a bucket, from the permissions in IAM."""


def _uses_buckets(action):
    return action == '*' or action.startswith('s3:') and action != 's3:ListAllMyBuckets'


def _allowed(permissions):
    """What policies allow for S3: bucket, (kind, identity, source, policy) and what stands there, in the order of the tree."""
    for action, kinds in permissions.get('Action', {}).items():
        if _uses_buckets(action):
            for kind, effects in kinds.items():
                for identity, targets in effects.get('Allow', {}).items():
                    yield from _allowed_for(kind, identity, targets.get('Resource', {}))


def _allowed_for(kind, identity, resources):
    for resource, sources in resources.items():
        if resource == '*' or resource.startswith('arn:aws:s3:'):
            bucket = resource.partition('/')[0].rpartition(':')[2]
            for source, policies in sources.items():
                for policy, allowed in policies.items():
                    yield bucket, (kind, identity, source, policy), allowed


def _grants_by_bucket(permissions, buckets):
    """What holds for every bucket, and all that holds for those that a policy names: {(kind, …, policy): {'condition': …}}

    Most policies are for every bucket, so these grants are kept once and not for each of thousands of buckets.
    """
    everywhere, named = {}, {}
    for bucket, grant, allowed in _allowed(permissions):
        if bucket == '*':
            for grants in (everywhere, *named.values()):
                grants[grant] = allowed
        elif bucket in buckets:  # Open question: this is the ID, so a policy with the name of a bucket is not found.
            if bucket not in named:
                named[bucket] = dict(everywhere)
            named[bucket][grant] = allowed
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
        for kind, identities in (_by_kind(named[key]) if key in named else for_every_bucket).items():
            bucket[kind] = dict(identities)
            bucket[f'{kind}_count'] = len(identities)
