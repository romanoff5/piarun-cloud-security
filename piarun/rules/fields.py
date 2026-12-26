"""Fields of rule files and rulesets, and what is wrong with those of one file (docs/pci/RULE-FORMAT.md)."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any


TEXTS = 'texts'
REQUIRED: Mapping[str, type | str] = {'description': str, 'dashboard_name': str, 'path': str, 'conditions': list}
FIELDS: Mapping[str, type | str] = {
    **REQUIRED, 'rationale': str, 'remediation': str, 'references': TEXTS, 'compliance': list, 'key': str, 'keys': TEXTS,
    'arg_names': TEXTS, 'display_path': str, 'id_suffix': str, 'class_suffix': str, 'evidence_policy': str, 'evidence': dict,
    'finding_category': str, 'policy_requirement': str}
RULESET_FIELDS = frozenset((
    'about', 'rules', 'schema_version', 'profile_id', 'profile_version', 'policy_thresholds', 'source_default_ruleset',
    'sources', 'benchmark', 'control_mappings'))


def _has_type(value: Any, kind: type | str) -> bool:
    if isinstance(kind, type):
        return isinstance(value, kind)
    return isinstance(value, list) and all(isinstance(text, str) for text in value)


def wrong_fields(rule: Mapping[str, Any]) -> dict[str, str]:
    """{field: message} for fields that nobody knows and values of a wrong type."""
    unknown = {name: f'unknown field {ascii(name[:80])}' for name in rule if name not in FIELDS}
    return unknown | {name: f'{name} has a wrong type' for name, kind in FIELDS.items()
                      if name in rule and not _has_type(rule[name], kind)}
