"""The names of the evidence of AWS rules, for whoever imports them from here.

Each service owns its evidence policies in a module of its own; ScoutSuite/core/evidence/owners.py lists them.
"""
from ScoutSuite.core.evidence import owners
from ScoutSuite.core.evidence.owners import FACTS as P5B_EVIDENCE_FIELDS, AROUND as JUDGED_WITH_THE_OBJECT_AROUND
from ScoutSuite.core.evidence.policies import (
    OBSERVED_FIELDS_POLICY, OBSERVED_TYPES, UNREAD_VALUES, EvidencePolicy, evidence_policy_of)
from ScoutSuite.core.evidence.walk import _walk_resources, evaluate_rule_evidence

# accessanalyzer
from ScoutSuite.core.evidence.accessanalyzer import classify_accessanalyzer_region, classify_access_analyzer
# acm
from ScoutSuite.core.evidence.acm import classify_acm_expiring_cert, classify_acm_imported_renewal
# athena
from ScoutSuite.core.evidence.athena import classify_p2_athena_enforcement, classify_p2_athena_kms
# awslambda
from ScoutSuite.core.evidence.awslambda import (
    classify_lambda_environment_secrets, classify_lambda_runtime, classify_p5d_external_invoke)
# backup
from ScoutSuite.core.evidence.backup import (
    classify_backup_protected_resource, classify_backup_vault_lock, classify_p3a_backup_failed,
    classify_p3a_backup_validation, classify_p3a_backup_freshness)
# bedrock
# Without public names; SCOPED_POLICIES has its rule files.
# cloudtrail
from ScoutSuite.core.evidence.cloudtrail import (
    classify_cloudtrail_data_events, classify_cloudtrail_data_coverage, classify_cloudtrail_root_write_event)
# cloudwatch
from ScoutSuite.core.evidence.cloudwatch import (
    classify_cloudwatch_security_metric_alerting, classify_p2_log_retention, classify_p2_log_kms,
    classify_p2_alarm_actions, classify_policy_log_retention)
# ec2
from ScoutSuite.core.evidence.ec2 import (
    classify_ec2_user_data_secrets, classify_ec2_direct_public_https, classify_imds_v2, classify_m10q_ec2_inspector,
    classify_p2_account_imds, classify_p2_sg_egress, classify_p2_ssh_reuse, classify_p3d_broad_s3_read,
    classify_p4a_ec2_detailed)
# ecr
from ScoutSuite.core.evidence.ecr import (
    classify_ecr_registry_scanning, classify_ecr_tag_mutability, classify_m10q_ecr_image_scanning)
# ecs
from ScoutSuite.core.evidence.ecs import (
    classify_ecs_environment_secrets, classify_ecs_writable_root, classify_ecs_task_privilege,
    classify_ecs_container_insights)
# efs
from ScoutSuite.core.evidence.efs import classify_efs_encryption
# eks
from ScoutSuite.core.evidence.eks import (
    classify_eks_control_plane_audit, classify_eks_api_endpoint, classify_p3a_eks_cluster_admin, classify_p3a_eks_admin,
    classify_p5d_eks_cluster)
# elb
from ScoutSuite.core.evidence.elb import classify_classic_elb_policy
# elbv2
from ScoutSuite.core.evidence.elbv2 import (
    classify_alb_listener_tls, classify_alb_waf_protection, classify_p3b_backend_bypass, classify_p3b_hostname_cert,
    classify_p3d_alb_mismatch, classify_p3d_other_unhealthy)
# glue
from ScoutSuite.core.evidence.glue import classify_p2_glue_catalog, classify_p2_glue_password
# guardduty
from ScoutSuite.core.evidence.guardduty import classify_guardduty_region, classify_guardduty_detector
# iam
from ScoutSuite.core.evidence.iam import (
    classify_service_role_trust, classify_persistent_iam_key, classify_p4a_security_contact,
    classify_p4b_passrole_candidate, classify_p4b_broad_oidc, classify_p4b_privileged_oidc, classify_p4b2_user_passrole,
    classify_p4b2_user_assumerole, classify_p4b2_role_assumerole, classify_p4b2_group_passrole,
    classify_p4b2_oidc_audience, classify_p4b2_oidc_subject, classify_p4b2_analyzer_warning, classify_p5d_delegation,
    classify_p6d_data_path, classify_p5d_eks_role)
# identitycenter
from ScoutSuite.core.evidence.identitycenter import (
    classify_identitycenter_admin_assignment, classify_identitycenter_admin, classify_identitycenter_broad,
    classify_identitycenter_cross_account)
# inspector2
from ScoutSuite.core.evidence.inspector2 import (
    classify_inspector2_account, classify_inspector2_coverage, classify_inspector2_member)
# kms
from ScoutSuite.core.evidence.kms import classify_kms_automatic_rotation
# macie
from ScoutSuite.core.evidence.macie import (
    classify_macie_session, classify_macie_configuration, classify_macie_bucket, classify_macie_recency,
    classify_macie_execution)
# networkfirewall
# Without public names; SCOPED_POLICIES has its rule files.
# organizations
from ScoutSuite.core.evidence.organizations import classify_organizations_features, classify_organizations_scp
# rds
from ScoutSuite.core.evidence.rds import (
    classify_rds_deletion_protection, classify_rds_cluster_deletion_protection, classify_rds_ca_lifecycle,
    classify_rds_proxy_tls, classify_p3a_rds_empty, classify_p3a_rds_unavailable, classify_p3a_rds_degraded,
    classify_p3d_rds_metric_alarm, classify_p3d_rds_event_subscription, classify_p4a_rds_enhanced_monitoring,
    classify_p4a_rds_query_metrics, classify_p4a_rds_iam_auth, classify_p4a_rds_baseline)
# s3
from ScoutSuite.core.evidence.s3 import (
    classify_s3_encryption, classify_s3_block_public_access, classify_s3_secure_transport, classify_s3_bucket_exposure,
    classify_m10q_s3_backup, classify_m10q_s3_target_reference, classify_p3b_object_lock,
    classify_p3b_object_lock_default_retention, classify_p5d_cross_account)
# secretsmanager
from ScoutSuite.core.evidence.secretsmanager import (
    classify_secret_rotation, classify_secret_unused, classify_secret_policy_public,
    classify_secret_policy_cross_account)
# securityhub
from ScoutSuite.core.evidence.securityhub import classify_securityhub_subscription, classify_securityhub_standard
# ssm
from ScoutSuite.core.evidence.ssm import (
    classify_ssm_unmanaged, classify_ssm_offline, classify_ssm_scan_unverified, classify_ssm_security_noncompliant,
    classify_ssm_missing_patches, classify_p2_ssm_public, classify_p4a_ssm_sharing_setting)
# vpc
from ScoutSuite.core.evidence.vpc import classify_p4a_default_vpc
# wafv2
from ScoutSuite.core.evidence.wafv2 import (
    classify_waf_explicit_rate, classify_wafv2_association, classify_wafv2_empty_allow)
# all services
CLASSIFIERS = owners.merged('POLICIES')
SCOPED_POLICIES = {'networkfirewall-m10-m-v1': owners.networkfirewall.FILES, 'bedrock-m10-r-v1': owners.bedrock.FILES}
