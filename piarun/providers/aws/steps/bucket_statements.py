"""Which buckets a statement of an IAM policy can be about.

This is no decision about access. A denial, the policy of the bucket, a permissions boundary, the organization and the condition
of the statement can all refuse it, and whether an action fits a bucket or its objects is not checked.
"""
from bisect import bisect_left
import re

from piarun.model.iam_patterns import matches, matches_all_below, matches_below

EVERY = '*'
LAST = '\U0010ffff'  # Sorts after everything that a name can have.
VARIABLE = re.compile(r'\$\{[^}]*\}')


def as_list(value):
    return value if isinstance(value, list) else [value]


def allows_bucket_actions(statement):
    """Whether it allows an action of S3 for buckets or objects."""
    if statement['Effect'] != 'Allow':
        return False
    if 'Action' in statement:
        actions = [action.lower() for action in as_list(statement['Action'])]
        return any(matches_below(action, 's3:') and action != 's3:listallmybuckets' for action in actions)
    return not any(matches_all_below(action.lower(), 's3:') for action in as_list(statement['NotAction']))


def buckets_of(statement, partition, names):
    """The names of the buckets that a statement can be about, out of the sorted names of a partition.

    A partition of None is unknown, and every one fits then.
    """
    if 'Resource' in statement:
        # The value of a variable such as ${aws:username} is unknown, so it can be any text.
        patterns = _name_patterns([VARIABLE.sub(EVERY, resource) for resource in as_list(statement['Resource'])], partition)
        if any(not pattern.strip(EVERY) for pattern in patterns if pattern):
            return set(names)
        return {name for pattern in patterns for name in _candidates(pattern, names)
                if matches(pattern, name) or matches_below(pattern, f'{name}/')}
    excluded = [resource for resource in as_list(statement['NotResource']) if not VARIABLE.search(resource)]
    patterns = _name_patterns(excluded, partition)
    itself = {name for pattern in patterns for name in _candidates(pattern, names) if matches(pattern, name)}
    objects = {name for pattern in patterns for name in _candidates(pattern, names) if matches_all_below(pattern, f'{name}/')}
    return set(names) - (itself & objects)


def _candidates(pattern, names):
    """The names that start like the pattern. An account can have thousands of buckets, and most patterns are for a few."""
    start = re.match('[^*?/]*', pattern)[0]
    return names[bisect_left(names, start):bisect_left(names, start + LAST)]


def is_about_every_bucket(statement):
    """The usual case: one of the resources is `*`."""
    return EVERY in as_list(statement.get('Resource'))


def _name_patterns(resources, partition):
    return [name for name in (_name_pattern(resource, partition) for resource in resources) if name is not None]


def _name_pattern(resource, partition):
    """The part of an ARN with the name, or None if it is not for a bucket of the partition. IAM fills up a short ARN with `*`."""
    if resource == EVERY:
        return EVERY
    parts = resource.split(':', 5)
    prefix, its_partition, service, region, account, name = parts + [EVERY] * (6 - len(parts))
    fits = prefix == 'arn' and matches(service, 's3') and matches(region, '') and matches(account, '')
    return name if fits and (partition is None or matches(its_partition, partition)) else None
