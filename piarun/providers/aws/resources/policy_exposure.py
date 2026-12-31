"""Who can use a resource according to its policy. Secrets, streams, event buses and MSK clusters use it."""
import re

ACCOUNT_IN_PRINCIPAL = re.compile(r'^(?:arn:aws[a-zA-Z-]*:(?:iam|sts)::)?(\d{12})(?::|$)')
# Condition keys that bind a wildcard principal to an identifiable caller set.
RESTRICTING_CONDITION_KEYS = frozenset(key.lower() for key in (
    'aws:PrincipalOrgID', 'aws:PrincipalOrgPaths', 'aws:PrincipalAccount', 'aws:PrincipalArn',
    'aws:SourceAccount', 'aws:SourceArn', 'aws:SourceOrgID', 'aws:SourceOrgPaths',
    'aws:SourceVpc', 'aws:SourceVpce', 'aws:userid'))


def _as_list(value):
    return value if isinstance(value, list) else [value]


def _restricting_condition(condition):
    if not isinstance(condition, dict):
        return False
    return any(isinstance(block, dict) and any(str(key).lower() in RESTRICTING_CONDITION_KEYS for key in block)
               for block in condition.values())


def _openness(statement):
    """(public, conditional, unknown, or None if it is not for everyone; the principals of AWS that it names)

    AWS does not support Allow with NotPrincipal and does not say whom it lets in, so it is unknown, whatever its condition.
    https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_notprincipal.html
    """
    if 'Principal' not in statement:
        return 'unknown', []
    principal = statement['Principal']
    aws = principal.get('AWS') if isinstance(principal, dict) else principal
    named = [] if aws is None else _as_list(aws)
    if '*' in named and all(isinstance(value, str) for value in named):
        return 'conditional' if _restricting_condition(statement.get('Condition')) else 'public', []
    return None, named


def _foreign(principals, account_id):
    """Those of another account. None if the account of one cannot be read."""
    accounts = [ACCOUNT_IN_PRINCIPAL.match(value) if isinstance(value, str) else None for value in principals]
    if None in accounts:
        return None
    return [value for value, account in zip(principals, accounts) if account[1] != account_id]


def analyze_policy(policy, policy_status, account_id):
    """Return (exposure, external_principals) for a resource policy.

    exposure is one of none, private, conditional, cross_account, public, unknown.
    """
    if policy_status == 'none':
        return 'none', []
    statements = policy.get('Statement') if policy_status == 'present' and isinstance(policy, dict) else None
    statements = [statements] if isinstance(statements, dict) else statements
    if not isinstance(statements, list) or not all(isinstance(statement, dict) for statement in statements):
        return 'unknown', []
    found, external = set(), []
    for statement in statements:
        if statement.get('Effect') != 'Allow':
            continue
        openness, named = _openness(statement)
        foreign = _foreign(named, account_id)
        if foreign is None:
            return 'unknown', []
        found.add(openness)
        external += foreign
    external = list(dict.fromkeys(external))
    if external:
        found.add('cross_account')
    return next((kind for kind in ('public', 'unknown', 'cross_account', 'conditional') if kind in found), 'private'), external
