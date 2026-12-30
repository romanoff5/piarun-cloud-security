"""Whether a statement of an AWS policy lets everyone in.

A condition is a limit only if it names the caller or its network with a fixed value. "Only with TLS" limits nobody.
https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html, "The meaning of public"
"""
from __future__ import annotations

from collections.abc import Mapping
import re
from typing import Any

from piarun.rules.addresses import network_of
from piarun.rules.answers import Undecided, any_element
from piarun.rules.policies import EVERYONE
from piarun.rules.reading import is_missing, plain_text, texts_of


ADDRESS = 'aws:sourceip'
CALLERS = frozenset((
    'aws:principalaccount', 'aws:principalarn', 'aws:principalorgid', 'aws:principalorgpaths', 'aws:principalservicename',
    'aws:sourceaccount', 'aws:sourcearn', 'aws:sourceorgid', 'aws:sourceorgpaths', 'aws:sourceowner', 'aws:sourcevpc',
    'aws:sourcevpcarn', 'aws:sourcevpce', 'aws:userid', 'aws:vpceaccount', 'aws:vpceorgid', 'aws:vpceorgpaths',
    'kms:calleraccount', 's3:dataaccesspointaccount', 's3:dataaccesspointarn'))
# Operators that a caller passes only by having the value. With "IfExists" or "ForAllValues", one without the key passes too.
ARNS = frozenset(('arnequals', 'arnlike'))
NAMING = ARNS | {'stringequals', 'stringequalsignorecase', 'stringlike'}
WIDEST = {4: 8, 6: 32}  # Shortest prefix that still names a network and not a part of the internet.
WILDCARD = re.compile('[*?]')
OWNER = re.compile(r'(arn:[^:*?]*:[^:*?]*:[^:*?]*:[0-9]{12}:|o-[a-z0-9]+/)')
# An ARN operator compares each part of an ARN on its own, so a wildcard for the Region cannot reach the account.
# https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_condition_operators.html
OWNER_ANYWHERE = re.compile(OWNER.pattern.replace('[^:*?]*:[0-9]', '[^:]*:[0-9]'))


def _is_fixed(value: Any, owner: re.Pattern[str]) -> bool:
    """Without a variable, and without a wildcard unless a fixed account or organization stands before it."""
    text = plain_text(value, 'a condition that is no text')
    return bool(text) and '${' not in text and (bool(owner.match(text)) or not WILDCARD.search(text))


def _is_network(value: Any) -> bool:
    network = network_of(value)
    return network.prefixlen >= WIDEST[network.version] or network.is_private


def _limits(operator: str, tests: Any) -> bool:
    """Whether one operator of a condition names callers. Several values are alternatives, so each has to be fixed."""
    if not isinstance(tests, Mapping):
        raise Undecided('a condition that cannot be read')
    name = operator.lower().removeprefix('foranyvalue:')
    owner = OWNER_ANYWHERE if name in ARNS else OWNER
    for key, values in tests.items():
        values = values if isinstance(values, (tuple, list)) else (values,)
        if name == 'ipaddress' and key.lower() == ADDRESS and values and all(map(_is_network, values)):
            return True
        if name in NAMING and key.lower() in CALLERS and values and all(_is_fixed(value, owner) for value in values):
            return True
    return False


def _is_everyone(principal: Any) -> bool:
    if isinstance(principal, Mapping):
        principal = principal.get('AWS', ())
    if not isinstance(principal, (str, tuple, list)):
        raise Undecided('a principal that is neither a text nor a list')
    return EVERYONE in texts_of(principal)


def allows_everyone(value: Any, _: Any) -> bool:
    if not isinstance(value, Mapping) or is_missing(value.get('Principal')):
        raise Undecided('a statement without a principal')
    if not _is_everyone(value['Principal']):
        return False
    condition = value.get('Condition')
    if is_missing(condition):
        return True
    if not isinstance(condition, Mapping):
        raise Undecided('a condition that cannot be read')
    return not any_element(condition.items(), lambda part: _limits(*part))
