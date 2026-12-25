"""Does a resource policy let everyone in?"""

EVERYONE = ('*', {'AWS': '*'}, {'AWS': ['*']})


def allows_everyone(policy):
    """True, False, or None if the policy cannot be read. A missing policy is for the caller to interpret.

    Only an unconditional Allow for everyone counts, and not if a conditional Deny takes most of it back.
    The conditions themselves are not judged.
    """
    statements = policy.get('Statement') if isinstance(policy, dict) else None
    statements = [statements] if isinstance(statements, dict) else statements
    if not isinstance(statements, list) or not all(isinstance(row, dict) for row in statements):
        return None
    if any(row.get('Effect') == 'Deny' and row.get('Condition') for row in statements):
        return False
    return any(row.get('Effect') == 'Allow' and not row.get('Condition') and
               ('NotPrincipal' in row or row.get('Principal') in EVERYONE) for row in statements)
