"""Opt-in Kubernetes violation identity and scoped exceptions for reporting tests."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from hashlib import sha256

from piarun.contracts.json_text import dump, thaw
from piarun.engine.exceptions import Entries
from piarun.model import CheckedItem, Finding, Inventory, ResourceRef


_CONTEXT = frozenset({'profile', 'policyRevision', 'serverVersion', 'serverMinor'})
_UNORDERED = frozenset({
    'subjects', 'administrativeRules', 'rules', 'containers', 'initContainers', 'ephemeralContainers',
    'verbs', 'resources', 'apiGroups', 'resourceNames', 'nonResourceURLs', 'violations', 'unobservedTargets',
    'accessModes', 'volumes', 'unresolved', 'roleEvidenceGaps', 'approvals',
})


def member_identity(item: CheckedItem, uid: object) -> tuple | None:
    """Use the observed object instance and its member, when the item names one."""
    if item.evidence is None:
        return None
    if not isinstance(item.resource, ResourceRef):
        return _place_identity(item)
    place = item.resource.place
    if place.provider != 'kubernetes' or type(uid) is not str or not uid or item.evidence.values.get('uid') != uid:
        return None
    return place.sort_key(), item.resource.kind, item.resource.within, item.resource.id, uid, item.setting, item.key


def _place_identity(item: CheckedItem) -> tuple | None:
    place = item.resource
    if place.provider != 'kubernetes':
        return None
    targets = item.evidence.values.get('unobservedTargets', ())
    if type(targets) is not tuple:
        return None
    names = tuple(sorted({target.get('policy') for target in targets
                          if isinstance(target, Mapping) and type(target.get('policy')) is str and target['policy']}))
    if not names and not item.setting:
        return None
    return place.sort_key(), names, item.setting, item.key


def _canonical(value, field='', parent=''):
    if isinstance(value, dict):
        return {key: _canonical(nested, key, field) for key, nested in value.items()}
    if isinstance(value, list):
        items = [_canonical(nested, parent=field) for nested in value]
        if field in _UNORDERED or parent == 'administrativeConditions':
            items.sort(key=dump)
        return items
    return value


def member_exception_key(rule_id: str, item: CheckedItem, uid: object) -> str | None:
    """Bind every scoped item to the observed violation. The raw member name remains in reports."""
    identity = member_identity(item, uid)
    if identity is None or not rule_id.startswith('KSPM-'):
        return None
    context = _CONTEXT - {'serverVersion'} if rule_id == 'KSPM-CL-01' else _CONTEXT
    values = {name: value for name, value in thaw(item.evidence.values).items() if name not in context}
    content = (rule_id, identity, item.evidence.source, _canonical(values))
    return 'k2:' + sha256(dump(content).encode('ascii')).hexdigest()[:32]


def accept_modern(finding: Finding, accepted: dict, inventory: Inventory) -> Finding:
    """Apply exact keyed exceptions to observed Kubernetes violations only."""
    if not finding.rule_id.startswith('KSPM-'):
        return finding
    selected = accepted.get(finding.service, {}).get(finding.rule_id, ())
    entries = Entries.of(selected)
    uids = {resource.ref: resource.properties.get('uid') for resource in inventory.resources}
    excepted = {item for item in finding.flagged if _accept_item(finding.rule_id, item, entries, inventory, uids)}
    return replace(finding, items=tuple(item for item in finding.items if item not in excepted),
                   excepted=(*finding.excepted, *excepted))


def _accept_item(rule_id: str, item: CheckedItem, entries: Entries, inventory: Inventory, uids: dict) -> bool:
    place = item.resource.place if isinstance(item.resource, ResourceRef) else item.resource
    if place.provider != 'kubernetes':
        return False
    key = member_exception_key(rule_id, item, uids.get(item.resource))
    return key is not None and entries.name(replace(item, key=key), inventory)
