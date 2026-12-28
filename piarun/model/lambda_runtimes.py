"""Whether AWS still supports the runtime of a Lambda function, from the dates that it published."""
from datetime import date, datetime, timezone
from functools import lru_cache
import json
from pathlib import Path

CATALOG = Path(__file__).resolve().parents[1] / 'providers/aws/rules/catalogs/lambda-runtimes-2026-11.json'


@lru_cache(maxsize=1)
def _lambda_runtime_catalog():
    data = json.loads(CATALOG.read_text(encoding='utf-8'))
    dates = data.get('deprecation_dates')
    if data.get('schema_version') != 1 or not data.get('catalog_version') or not isinstance(dates, dict):
        raise ValueError('Invalid Lambda runtime catalog')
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
    if as_of is None:
        as_of = datetime.now(timezone.utc).date()
    elif isinstance(as_of, datetime):
        as_of = as_of.date()
    deprecation = _lambda_runtime_catalog().get(runtime)
    if deprecation is None:
        return 'unknown'
    return 'insecure' if as_of >= deprecation else 'secure'
