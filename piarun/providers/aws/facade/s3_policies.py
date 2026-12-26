"""Policies in the answers of S3 Control."""
import json


def as_policy(raw):
    """The document in a JSON text, or None if there is none."""
    try:
        parsed = json.loads(raw)
    except (ValueError, TypeError):
        return None
    return parsed if isinstance(parsed, dict) else None


def multi_region_policies(answer: dict) -> dict:
    """The policy that is in force, and a different one that AWS has not put into force in every Region yet."""
    versions = answer.get('Policy') or {}
    established, proposed = (as_policy((versions.get(state) or {}).get('Policy')) for state in ('Established', 'Proposed'))
    changing = proposed is not None and proposed != established
    return {'policy_document': established, **({'proposed_policy_document': proposed} if changing else {})}
