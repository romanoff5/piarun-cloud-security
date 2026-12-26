"""Evidence about EKS clusters and who may use them."""
POLICIES = {}
# What a finding claims. Other policies claim an observed configuration.
CLAIMS = {
    'p5d-eks-cluster-v1': 'POTENTIAL_ATTACK_PATH',
}
# Simple, non-secret attributes that a report may show. No other field gets into it.
FACTS = ('cluster_arn', 'oidc_issuer', 'p5d_workload_identity_status', 'pod_identity_inventory_status')
