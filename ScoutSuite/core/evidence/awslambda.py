"""Evidence about Lambda functions."""
POLICIES = {}
# The rule points at this value, and the classifier needs the object around it.
AROUND = {
    'lambda-managed-runtime-v1': 'runtime_lifecycle_status',
}
# What a finding claims. Other policies claim an observed configuration.
CLAIMS = {
    'p5d-external-invoke-review-v1': 'RESOURCE_POLICY_REVIEW',
}
# Simple, non-secret attributes that a report may show. No other field gets into it.
FACTS = ('arn', 'role_arn', 'p5d_resource_policy_review')
