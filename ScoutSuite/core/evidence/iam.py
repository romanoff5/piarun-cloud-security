"""Evidence about IAM: users, groups, roles and the contact for security."""
from ScoutSuite.core.evidence.states import _p4a_state, _p5d_state


def classify_service_role_trust(role):
    if not isinstance(role, dict):
        return 'unknown'
    return {'missing': 'insecure', 'scoped': 'secure',
            'not_applicable': 'not_applicable'}.get(
                role.get('service_trust_scope_status'), 'unknown')


def classify_persistent_iam_key(user):
    if not isinstance(user, dict):
        return 'unknown'
    return {'active': 'insecure', 'none': 'secure'}.get(
        user.get('persistent_key_review_status'), 'unknown')


def classify_p4a_security_contact(resource):
    return _p4a_state(resource, 'security_contact_status',
                       ('missing',), ('configured',))


def classify_p4b_passrole_candidate(resource):
    if not isinstance(resource, dict):
        return 'unknown'
    return 'insecure' if resource.get('p4b_passrole_path_status') == 'candidate' else (
        'not_applicable' if resource.get('p4b_passrole_path_status') == 'not_applicable'
        else 'unknown')


def classify_p4b_broad_oidc(resource):
    if not isinstance(resource, dict):
        return 'unknown'
    return 'insecure' if resource.get('p4b_oidc_scope_status') == 'broad_subject' else (
        'not_applicable' if resource.get('p4b_oidc_scope_status') in
        ('scoped_subject', 'not_applicable') else 'unknown')


def classify_p4b_privileged_oidc(resource):
    if not isinstance(resource, dict):
        return 'unknown'
    return 'insecure' if resource.get('p4b_privileged_oidc_status') == 'candidate' else (
        'not_applicable' if resource.get('p4b_privileged_oidc_status') == 'not_applicable'
        else 'unknown')


def _p4b2_review(resource, field, candidate='candidate', not_applicable=()):
    if not isinstance(resource, dict):
        return 'unknown'
    value = resource.get(field)
    return ('insecure' if value == candidate else
            'not_applicable' if value in not_applicable else 'unknown')


def classify_p4b2_user_passrole(resource):
    return _p4b2_review(resource, 'p4b2_user_passrole_status')


def classify_p4b2_user_assumerole(resource):
    return _p4b2_review(resource, 'p4b2_user_assumerole_status')


def classify_p4b2_role_assumerole(resource):
    return _p4b2_review(resource, 'p4b2_role_assumerole_status')


def classify_p4b2_group_passrole(resource):
    return _p4b2_review(resource, 'p4b2_group_passrole_status')


def classify_p4b2_oidc_audience(resource):
    return _p4b2_review(resource, 'p4b2_oidc_audience_status',
                        'review', ('scoped', 'not_applicable'))


def classify_p4b2_oidc_subject(resource):
    return _p4b2_review(resource, 'p4b2_oidc_subject_status',
                        'review', ('scoped', 'not_applicable'))


def classify_p4b2_analyzer_warning(resource):
    return _p4b2_review(resource, 'p4b2_access_analyzer_status',
                        'security_warning')


def classify_p5d_delegation(resource):
    return _p5d_state(resource, 'p5d_service_delegation_status')


def classify_p6d_data_path(resource):
    return _p5d_state(resource, 'p6d_data_path_status')


def classify_p5d_eks_role(resource):
    return _p5d_state(resource, 'p5d_eks_identity_status')


POLICIES = {
    'p5d-iam-delegation-v1': classify_p5d_delegation,
    'p6d-iam-data-path-v1': classify_p6d_data_path,
    'p5d-eks-role-v1': classify_p5d_eks_role,
    'iam-p4b2-user-passrole-v1': classify_p4b2_user_passrole,
    'iam-p4b2-user-assumerole-v1': classify_p4b2_user_assumerole,
    'iam-p4b2-role-assumerole-v1': classify_p4b2_role_assumerole,
    'iam-p4b2-group-passrole-v1': classify_p4b2_group_passrole,
    'iam-p4b2-oidc-audience-v1': classify_p4b2_oidc_audience,
    'iam-p4b2-oidc-subject-v1': classify_p4b2_oidc_subject,
    'iam-p4b2-analyzer-warning-v1': classify_p4b2_analyzer_warning,
    'iam-p4b-passrole-v1': classify_p4b_passrole_candidate,
    'iam-p4b-oidc-subject-v1': classify_p4b_broad_oidc,
    'iam-p4b-privileged-oidc-v1': classify_p4b_privileged_oidc,
    'p4a-security-contact-v1': classify_p4a_security_contact,
    'iam-service-trust-scope-v1': classify_service_role_trust,
    'iam-persistent-key-review-v1': classify_persistent_iam_key,
}
# What a finding claims. Other policies claim an observed configuration.
CLAIMS = {
    'p5d-iam-delegation-v1': 'POTENTIAL_ATTACK_PATH',
    'p5d-eks-role-v1': 'POTENTIAL_ATTACK_PATH',
    'p6d-iam-data-path-v1': 'POTENTIAL_ATTACK_PATH',
    'iam-p4b-passrole-v1': 'POTENTIAL_ATTACK_PATH',
    'iam-p4b-privileged-oidc-v1': 'POTENTIAL_ATTACK_PATH',
    'iam-p4b2-user-passrole-v1': 'POTENTIAL_ATTACK_PATH',
    'iam-p4b2-user-assumerole-v1': 'POTENTIAL_ATTACK_PATH',
    'iam-p4b2-role-assumerole-v1': 'POTENTIAL_ATTACK_PATH',
    'iam-p4b2-group-passrole-v1': 'POTENTIAL_ATTACK_PATH',
}
# Simple, non-secret attributes that a report may show. No other field gets into it.
FACTS = ('arn', 'name', 'p4b_passrole_path_status', 'p4b_passrole_target_arns', 'p4b_privileged_oidc_status',
         'p4b2_user_passrole_status', 'p4b2_user_assumerole_status', 'p4b2_role_assumerole_status',
         'p4b2_group_passrole_status', 'p4b2_oidc_audience_status', 'p4b2_oidc_subject_status',
         'p4b2_access_analyzer_status', 'p5d_service_delegation_status', 'p5d_service_delegation_edges',
         'p5d_ecs_execution_review_status', 'p5d_eks_identity_status', 'p6d_data_path_status', 'p6d_data_access_status',
         'p6d_data_access_classes')
