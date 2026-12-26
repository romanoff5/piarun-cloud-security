"""Evidence about EKS clusters and who may use them."""
from ScoutSuite.bridge.address_ranges import whole_internet
from ScoutSuite.core.evidence.states import _p3a_status, _p5d_state


def classify_eks_control_plane_audit(cluster):
    if not isinstance(cluster, dict):
        return 'unknown'
    status = cluster.get('audit_logging_enabled')
    if status is True:
        return 'secure'
    if status is False:
        return 'insecure'
    return 'unknown'


def classify_eks_api_endpoint(cluster):
    """Public endpoint exposure requires explicit CIDR evidence."""
    if not isinstance(cluster, dict):
        return 'unknown'
    public = cluster.get('public_endpoint_access')
    if public is False:
        return 'secure'
    if public is not True:
        return 'unknown'
    cidrs = cluster.get('public_access_cidrs')
    if not isinstance(cidrs, list) or not cidrs or any(
            not isinstance(value, str) for value in cidrs):
        return 'unknown'
    return 'insecure' if whole_internet(cidrs) else 'secure'


def classify_p3a_eks_cluster_admin(resource):
    return _p3a_status(resource, 'admin_grant_status', ('cluster_admin',),
                       (), ('not_detected', 'admin'))


def classify_p3a_eks_admin(resource):
    return _p3a_status(resource, 'admin_grant_status', ('admin',),
                       (), ('not_detected', 'cluster_admin'))


def classify_p5d_eks_cluster(resource):
    return _p5d_state(resource, 'p5d_workload_identity_status')


POLICIES = {
    'p5d-eks-cluster-v1': classify_p5d_eks_cluster,
    'eks-api-cluster-admin-v1': classify_p3a_eks_cluster_admin,
    'eks-api-wide-admin-v1': classify_p3a_eks_admin,
    'eks-api-endpoint-v1': classify_eks_api_endpoint,
    'eks-control-plane-audit-v1': classify_eks_control_plane_audit,
}
# What a finding claims. Other policies claim an observed configuration.
CLAIMS = {
    'p5d-eks-cluster-v1': 'POTENTIAL_ATTACK_PATH',
}
# Simple, non-secret attributes that a report may show. No other field gets into it.
FACTS = ('cluster_arn', 'oidc_issuer', 'p5d_workload_identity_status', 'pod_identity_inventory_status')
