"""Evidence about Amazon Inspector: accounts, members and coverage."""


def classify_inspector2_account(account):
    """An incomplete or transitional Inspector2 state is never a verified pass."""
    if not isinstance(account, dict):
        return 'unknown'
    state = account.get('status')
    if state == 'ENABLED':
        return 'secure'
    if state in ('DISABLED', 'SUSPENDED'):
        return 'insecure'
    return 'unknown'


def classify_inspector2_coverage(resource):
    """Only confirmed INACTIVE scan records are flagged."""
    if not isinstance(resource, dict):
        return 'unknown'
    status = resource.get('scan_status')
    if status == 'ACTIVE':
        return 'secure'
    if status == 'INACTIVE':
        return 'insecure'
    return 'unknown'


def classify_inspector2_member(member):
    """Member account visibility is not equivalent to healthy account state."""
    if not isinstance(member, dict):
        return 'unknown'
    status = member.get('account_status')
    if status == 'ENABLED':
        return 'secure'
    if status in ('DISABLED', 'SUSPENDED'):
        return 'insecure'
    return 'unknown'


POLICIES = {
    'inspector2-member-state-v1': classify_inspector2_member,
    'inspector2-account-state-v1': classify_inspector2_account,
    # Account and individual scan enrollment share the same AWS state model.
    # Reuse one classifier instead of duplicating semantics.
    'inspector2-scan-type-state-v1': classify_inspector2_account,
    'inspector2-coverage-state-v1': classify_inspector2_coverage,
}
