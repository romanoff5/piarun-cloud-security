"""Evidence about assignments of IAM Identity Center."""


def classify_identitycenter_admin_assignment(assignment):
    """Warn on a confirmed AWS-managed AdministratorAccess assignment only."""
    if not isinstance(assignment, dict):
        return 'unknown'
    if assignment.get('administrator_access_managed_policy') is True:
        return 'insecure'
    if assignment.get('policy_collection_complete') is True:
        return 'not_applicable'  # Custom/inline privilege is not evaluated.
    return 'unknown'


def classify_identitycenter_admin(assignment):
    """Finding if explicitly observed; otherwise unknown on incomplete scope."""
    if not isinstance(assignment, dict):
        return 'unknown'
    if assignment.get('admin_candidate') is True:
        return 'insecure'
    if (assignment.get('policy_analysis_complete') is True
            and assignment.get('principal_resolved') is True
            and assignment.get('organization_coverage_status') == 'complete'):
        return 'secure'
    return 'unknown'


def classify_identitycenter_broad(assignment):
    if not isinstance(assignment, dict):
        return 'unknown'
    if assignment.get('broad_permissions_candidate') is True:
        return 'insecure'
    if (assignment.get('policy_analysis_complete') is True
            and assignment.get('principal_resolved') is True
            and assignment.get('organization_coverage_status') == 'complete'):
        return 'secure'
    return 'unknown'


def classify_identitycenter_cross_account(assignment):
    if not isinstance(assignment, dict):
        return 'unknown'
    if assignment.get('cross_account_admin_candidate') is True:
        return 'insecure'
    if (assignment.get('policy_analysis_complete') is True
            and assignment.get('principal_resolved') is True
            and assignment.get('organization_coverage_status') == 'complete'):
        return 'secure'
    return 'unknown'


POLICIES = {
    'identitycenter-admin-assignment-v1': classify_identitycenter_admin,
    'identitycenter-broad-assignment-v1': classify_identitycenter_broad,
    'identitycenter-cross-account-admin-v1': classify_identitycenter_cross_account,
    'identitycenter-admin-managed-policy-v1': classify_identitycenter_admin_assignment,
}
