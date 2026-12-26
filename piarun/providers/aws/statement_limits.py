"""Decide whether the condition of a policy statement limits who may use it.

Follows the definition of "public" that AWS gives for bucket policies: only a fixed value of one of these keys names the
caller.
https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html
"""
import ipaddress
import re


NAMES_CALLER = frozenset({
    'aws:principalaccount', 'aws:principalarn', 'aws:principalorgid', 'aws:principalorgpaths', 'aws:principalservicename',
    'aws:principalservicenameslist', 'aws:sourceaccount', 'aws:sourcearn', 'aws:sourceorgid', 'aws:sourceorgpaths',
    'aws:sourceowner', 'aws:sourcevpc', 'aws:sourcevpce', 'aws:userid', 's3:dataaccesspointaccount',
    's3:dataaccesspointarn'})
# Negated operators, "...IfExists" and "ForAllValues:" also accept callers for whom the key is absent or different.
COMPARISONS = frozenset({'stringequals', 'stringequalsignorecase', 'stringlike', 'arnequals', 'arnlike'})
NOT_FIXED = re.compile(r'[*?]|\$\{')
# A wildcard after the account or the organization still leaves the caller inside of it.
FIXED_OWNER = re.compile(r'(arn:[^:]*:[^:]*:[^:]*:\d{12}:|o-[a-z0-9]{10,32}/)[^$]*$')
WIDEST_RANGE = {4: 8, 6: 32}
# In a Deny these spare the named callers. They are also met, and so deny, when the request lacks the key.
NEGATIONS = {'stringnotequals': 'stringequals', 'stringnotequalsignorecase': 'stringequalsignorecase',
             'stringnotlike': 'stringlike', 'arnnotequals': 'arnequals', 'arnnotlike': 'arnlike', 'notipaddress': 'ipaddress'}
ALL_CALLERS, SOME_CALLERS, UNCLEAR = 'all but fixed callers', 'some callers', 'unclear'


def _is_fixed(value):
    return not NOT_FIXED.search(str(value)) or FIXED_OWNER.match(str(value)) is not None


def _is_narrow(value):
    try:
        network = ipaddress.ip_network(value, strict=False)
    except ValueError:
        return False
    return network.prefixlen >= WIDEST_RANGE[network.version]


def _limits_caller(operator, key, values):
    values = values if isinstance(values, list) else [values]
    operator, key = operator.lower().removeprefix('foranyvalue:'), key.lower()
    if operator == 'ipaddress' and key == 'aws:sourceip':
        return bool(values) and all(map(_is_narrow, values))
    return operator in COMPARISONS and key in NAMES_CALLER and bool(values) and all(map(_is_fixed, values))


def is_readable(condition):
    return isinstance(condition, dict) and all(isinstance(block, dict) for block in condition.values())


def allows_everyone(statement):
    """Whether nothing in the condition of a statement limits its callers. All parts must be met, so one limit is enough."""
    condition = statement.get('Condition') or {}
    return not any(_limits_caller(operator, key, values)
                   for operator, block in condition.items() for key, values in block.items())


def _denied_by(operator, key, values):
    positive = NEGATIONS.get(operator.lower().removesuffix('ifexists'))
    if positive:
        return ALL_CALLERS if _limits_caller(positive, key, values) else UNCLEAR
    if key.lower() == 'aws:securetransport' and operator.lower() in ('bool', 'boolifexists'):
        values = values if isinstance(values, list) else [values]
        return SOME_CALLERS if [str(value).lower() for value in values] == ['false'] else UNCLEAR
    return SOME_CALLERS if _limits_caller(operator, key, values) else UNCLEAR


def denied_callers(condition):
    """Whom a Deny with this condition stops. It needs all parts to be met, so one part that few callers meet decides."""
    if not is_readable(condition):
        return UNCLEAR
    parts = {_denied_by(operator, key, values) for operator, block in condition.items() for key, values in block.items()}
    if SOME_CALLERS in parts:
        return SOME_CALLERS
    return ALL_CALLERS if parts == {ALL_CALLERS} else UNCLEAR
