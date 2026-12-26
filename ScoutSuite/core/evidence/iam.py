"""Evidence about IAM: users, groups, roles and the contact for security."""
POLICIES = {}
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
