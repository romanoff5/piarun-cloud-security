"""Opt-in modern member identity and scoped exception behavior for reporting tests."""

from __future__ import annotations

from dataclasses import replace
from hashlib import sha256

from piarun.contracts.json_text import dump, thaw
from piarun.engine.exceptions import Entries
from piarun.model import CheckedItem, Finding, Inventory, ResourceRef


def member_identity(item: CheckedItem, uid: object) -> tuple | None:
    """Use the observed object instance and exact named member, independent of list order."""
    if not isinstance(item.resource, ResourceRef) or not item.key or type(uid) is not str or not uid:
        return None
    place = item.resource.place
    if place.provider != 'kubernetes' or item.evidence is None or item.evidence.values.get('uid') != uid:
        return None
    return place.sort_key(), item.resource.kind, item.resource.within, item.resource.id, uid, item.setting, item.key


def member_exception_key(rule_id: str, item: CheckedItem, uid: object) -> str | None:
    """Resolve an exact modern member key. Changed evidence requires reviewing the exception."""
    identity = member_identity(item, uid)
    if identity is None or not rule_id.startswith('KSPM-'):
        return None
    content = (rule_id, identity, item.evidence.source, thaw(item.evidence.values))
    return 'k1:' + sha256(dump(content).encode('ascii')).hexdigest()[:32]


def accept_modern(finding: Finding, accepted: dict, inventory: Inventory) -> Finding:
    """Apply existing exact-match semantics without a path-only fallback for named modern members."""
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
    if not item.key:
        return entries.accept(item, inventory)
    key = member_exception_key(rule_id, item, uids.get(item.resource))
    return key is not None and entries.name(replace(item, key=key), inventory)
