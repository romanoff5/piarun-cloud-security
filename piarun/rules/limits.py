"""Whether a statement of a policy without a principal, such as one of an IAM user, limits which requests it allows.

Who the caller is does not matter here: the policy belongs to an identity, and every request of it has the same account,
organization and ARN. Only a key that not every request has is a limit, such as the service that gets a role.
https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_condition-keys.html, "Availability" of each key
https://docs.aws.amazon.com/service-authorization/latest/reference/list_iam.html, iam:PassedToService
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from piarun.rules.answers import Undecided, any_element
from piarun.rules.public import ARNS, NAMING
from piarun.rules.reading import is_missing, plain_text


OF_SOME_REQUESTS = frozenset((
    'aws:calledvia', 'aws:calledviafirst', 'aws:calledvialast', 'aws:principalservicename', 'aws:principalservicenameslist',
    'aws:sourceaccount', 'aws:sourcearn', 'aws:sourceowner', 'aws:viaawsservice', 'iam:passedtoservice',
    'kms:calleraccount', 'kms:viaservice'))
CALLER = 'aws:principalarn'  # The only key with the ARN of the caller. Other ARNs belong to what is asked for.


def _is_fixed(value: Any) -> bool:
    """Not every value: something is left without the wildcards."""
    return bool(plain_text(value, 'a condition that is no text').strip('*?'))


def _limits(operator: str, tests: Any) -> bool:
    """Whether one operator of a condition is met by some requests only. Several values are alternatives."""
    if not isinstance(tests, Mapping):
        raise Undecided('a condition that cannot be read')
    name = operator.lower().removeprefix('foranyvalue:')
    if name not in NAMING:
        return False
    for key, values in tests.items():
        values = values if isinstance(values, (tuple, list)) else (values,)
        known = key.lower() in OF_SOME_REQUESTS or (name in ARNS and key.lower() != CALLER)
        if known and values and all(map(_is_fixed, values)):
            return True
    return False


def allows_every_request(value: Any, _: Any) -> bool:
    if not isinstance(value, Mapping):
        raise Undecided('a statement that cannot be read')
    condition = value.get('Condition')
    if is_missing(condition):
        return True
    if not isinstance(condition, Mapping):
        raise Undecided('a condition that cannot be read')
    return not any_element(condition.items(), lambda part: _limits(*part))
