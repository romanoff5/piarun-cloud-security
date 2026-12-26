"""Evidence about Lambda functions."""
import json
from functools import lru_cache
from pathlib import Path

from ScoutSuite.core.evidence.states import _p5d_state, _secret_detection_status


def classify_lambda_environment_secrets(function):
    return _secret_detection_status(function, 'env_secret_status')


@lru_cache(maxsize=1)
def _lambda_runtime_catalog():
    path = (Path(__file__).resolve().parents[2] / 'providers/aws/rules/catalogs'
            / 'lambda-runtimes-2026-11.json')
    data = json.loads(path.read_text(encoding='utf-8'))
    dates = data.get('deprecation_dates')
    if data.get('schema_version') != 1 or not data.get('catalog_version') or not isinstance(dates, dict):
        raise ValueError('Invalid Lambda runtime catalog')
    from datetime import date
    return {runtime: date.fromisoformat(value) for runtime, value in dates.items()}


def classify_lambda_runtime(function, as_of=None):
    """ZIP managed runtimes only. Image packages have no inspectable runtime."""
    if not isinstance(function, dict):
        return 'unknown'
    if function.get('package_type') == 'Image':
        return 'not_applicable'
    if function.get('package_type') not in (None, 'Zip'):
        return 'unknown'
    runtime = function.get('runtime')
    if not isinstance(runtime, str) or not runtime:
        return 'unknown'
    from datetime import datetime, timezone
    if as_of is None:
        as_of = datetime.now(timezone.utc).date()
    elif isinstance(as_of, datetime):
        as_of = as_of.date()
    deprecation = _lambda_runtime_catalog().get(runtime)
    if deprecation is None:
        return 'unknown'
    return 'insecure' if as_of >= deprecation else 'secure'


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
