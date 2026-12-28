"""Evidence about Lambda functions."""
from ScoutSuite.bridge.aws_verdicts import classify_lambda_runtime
from ScoutSuite.core.evidence.states import _p5d_state, _secret_detection_status


def classify_lambda_environment_secrets(function):
    return _secret_detection_status(function, 'env_secret_status')


def classify_p5d_external_invoke(resource):
    return _p5d_state(resource, 'p5d_resource_policy_review', review=True)


POLICIES = {
    'p5d-external-invoke-review-v1': classify_p5d_external_invoke,
    'lambda-environment-secrets-v1': classify_lambda_environment_secrets,
    'lambda-managed-runtime-v1': classify_lambda_runtime,
}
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
