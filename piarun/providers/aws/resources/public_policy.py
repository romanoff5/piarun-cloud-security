"""Read a resource policy: is it there, and does it let everyone in?"""
import json
import re

from piarun.providers.aws.statement_limits import ALL_CALLERS, denied_callers, SOME_CALLERS
from piarun.providers.aws import statement_limits


def load_policy(text):
    """(policy, status), where status is none, present or unknown."""
    if not text:
        return {}, 'none'
    # API Gateway returns the document with its quotes escaped a second time.
    for candidate in (text, f'"{text}"'):
        try:
            policy = json.loads(candidate)
            policy = json.loads(policy) if isinstance(policy, str) else policy
        except (TypeError, ValueError):
            continue
        if isinstance(policy, dict):
            return policy, 'present' if policy else 'none'
    return {}, 'unknown'


def _listed(value):
    return value if isinstance(value, list) else [value]


def _is_unsupported(row):
    """AWS does not support Allow with NotPrincipal, and does not say whom it lets in. See policy_exposure.py."""
    return row.get('Effect') == 'Allow' and 'Principal' not in row


def _is_for_everyone(row):
    principal = row.get('Principal')
    named = principal.get('AWS') if isinstance(principal, dict) else principal
    return 'NotPrincipal' in row or '*' in _listed(named) or _is_unsupported(row)


def _covers(deny, allow, element):
    """Whether a Deny names every action or resource of an Allow. Compares patterns as text, so False can mean "not known"."""
    denied = [] if 'Not' + element in deny else _listed(deny.get(element, '*'))
    allowed = ['*'] if 'Not' + element in allow else _listed(allow.get(element, '*'))
    case = re.IGNORECASE if element == 'Action' else 0
    patterns = [re.compile(re.escape(str(name)).replace(r'\*', '.*'), case) for name in denied]
    return all(any(pattern.fullmatch(str(name)) for pattern in patterns) for name in allowed)


def _still_open(allow, denials):
    """True, False or None (not known) for an Allow for everyone after the conditional Deny statements for everyone."""
    if not statement_limits.is_readable(allow.get('Condition') or {}):
        return None
    unclear = _is_unsupported(allow)
    if not unclear and not statement_limits.allows_everyone(allow):
        return False
    for deny in denials:
        callers = denied_callers(deny['Condition'])
        if callers == ALL_CALLERS and _covers(deny, allow, 'Action') and _covers(deny, allow, 'Resource'):
            return False
        unclear |= callers != SOME_CALLERS
    return None if unclear else True


def allows_everyone(policy):
    """True, False, or None if that cannot be told. A missing policy is for the caller to interpret.

    An Allow with NotPrincipal is not known. Any other counts unless its condition names a fixed network, organization or account. A conditional Deny closes it if
    just such callers are left. A Deny without a condition is not considered.
    """
    statements = policy.get('Statement') if isinstance(policy, dict) else None
    statements = [statements] if isinstance(statements, dict) else statements
    if not isinstance(statements, list) or not all(isinstance(row, dict) for row in statements):
        return None
    everyone = [row for row in statements if _is_for_everyone(row)]
    denials = [row for row in everyone if row.get('Effect') == 'Deny' and row.get('Condition')]
    answers = [_still_open(row, denials) for row in everyone if row.get('Effect') == 'Allow']
    return True if True in answers else None if None in answers else False
