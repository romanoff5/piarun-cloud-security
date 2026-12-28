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


def analyze_policy(policy, policy_status, account_id):
    """Return (exposure, external_principals) for a secret resource policy.

    exposure is one of none, private, conditional, cross_account, public, unknown.
    """
    if policy_status == 'none':
        return 'none', []
    if policy_status != 'present' or not isinstance(policy, dict):
        return 'unknown', []
    statements = policy.get('Statement')
    if isinstance(statements, dict):
        statements = [statements]
    if not isinstance(statements, list):
        return 'unknown', []
    public = conditional = False
    external = []
    for statement in statements:
        if not isinstance(statement, dict):
            return 'unknown', []
        if statement.get('Effect') != 'Allow':
            continue
        if 'NotPrincipal' in statement:
            public = True  # Allow + NotPrincipal grants everyone outside the exclusion.
            continue
        principal = statement.get('Principal')
        aws = principal.get('AWS') if isinstance(principal, dict) else principal
        values = [] if aws is None else _as_list(aws)
        if not all(isinstance(value, str) for value in values):
            return 'unknown', []
        if '*' in values:
            if _restricting_condition(statement.get('Condition')):
                conditional = True
            else:
                public = True
            continue
        for value in values:
            match = ACCOUNT_IN_PRINCIPAL.match(value)
            if match is None:
                return 'unknown', []
            if match.group(1) != account_id and value not in external:
                external.append(value)
    if public:
        return 'public', external
    if external:
        return 'cross_account', external
    return ('conditional' if conditional else 'private'), external
