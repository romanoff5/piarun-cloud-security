"""IAM actions behind the SDK operations the collectors call (see docs/aws-policy)."""

import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def load_operations():
    """'sdk-service:Operation' -> {IAM action: access level}"""
    path = Path(__file__).with_name('policy_actions.json')
    return json.loads(path.read_text(encoding='utf-8'))['operations']


def actions_for(service, operation):
    """IAM actions needed by one SDK operation; empty when the operation is not catalogued."""
    return sorted(load_operations().get(f'{service}:{operation}', ()))
