"""Finds collected objects by the identifier that another object names, and says why one is missing."""

from collections.abc import Iterable, Sequence
import enum

from piarun.model import ResourceRef, Results
from piarun.providers.azure.collectors.api import CollectionOperation
from piarun.providers.azure.collectors.catalog import CollectorCatalog
from piarun.scan.azure.catalogue import ENTRA


class RelationStatus(enum.Enum):
    RESOLVED = 'resolved'
    ABSENT = 'absent'              # The place was read completely, and no such object is there.
    UNREAD = 'unread'              # A collection gap can be the reason that it is missing.
    NOT_SELECTED = 'not_selected'  # Its service or Region was left out.
    UNDECLARED = 'undeclared'      # No operation reads objects of this type.
    EXTERNAL = 'external'          # It belongs to another tenant, or to a subscription outside of the assessment.
    AMBIGUOUS = 'ambiguous'        # Several objects have this identifier.


Answer = tuple[RelationStatus, ResourceRef | None]


def arm_type(identity: str) -> str | None:
    """'microsoft.network/virtualnetworks/subnets' for a subnet. None if the identifier names no provider resource."""
    parts = identity.strip('/').casefold().split('/')
    starts = [place for place in range(0, len(parts) - 3, 2) if parts[place] == 'providers']
    return '/'.join((parts[starts[-1] + 1], *parts[starts[-1] + 2::2])) if starts else None


class ObjectIndex:
    """Objects of several scopes. narrowed: the selection left out Regions, so a missing ARM resource proves nothing."""

    def __init__(self, scopes: Iterable[Results], catalog: CollectorCatalog, *, narrowed: bool = False) -> None:
        self._narrowed = narrowed
        self._scopes = {results.account.account.casefold(): results for results in scopes}
        self._operations = {op.key: op for op in catalog.operations}
        self._types: dict[str | None, CollectionOperation] = {}
        for op in catalog.operations:
            if not op.graph:
                self._types.setdefault(arm_type(self._sample(op)), op)
        self._objects: dict[tuple[str, str, str], list[ResourceRef]] = {}
        for account, results in self._scopes.items():
            for ref in (resource.ref for resource in results.inventory.resources):
                self._objects.setdefault((account, ref.place.service or '', ref.id.casefold()), []).append(ref)

    def arm(self, target_id: str, account: str) -> Answer:
        """account: the subscription of an identifier that names none, such as one of a built-in role."""
        parts = target_id.strip('/').casefold().split('/')
        named = parts[1] if parts[0] == 'subscriptions' and len(parts) > 1 else account.casefold()
        if named not in self._scopes:
            return RelationStatus.EXTERNAL, None
        operation = self._types.get(arm_type(target_id))
        return (RelationStatus.UNDECLARED, None) if operation is None else self._look_up(named, [operation], target_id)

    def directory(self, object_id: str, tenant: str, kinds: Sequence[str]) -> Answer:
        operations = [op for op in self._operations.values() if op.service == ENTRA and op.kind in kinds]
        if tenant.casefold() not in self._scopes:
            return RelationStatus.NOT_SELECTED, None
        if not operations:
            return RelationStatus.UNDECLARED, None
        return self._look_up(tenant.casefold(), operations, object_id)

    def _sample(self, op: CollectionOperation) -> str:
        """An identifier with the shape of what the operation returns."""
        parent = self._sample(self._operations[op.parent]) if op.parent else ''
        return op.path.format(subscription='s', parent=parent) + ('/x' if op.paginated else '')

    def _look_up(self, account: str, operations: list[CollectionOperation], target_id: str) -> Answer:
        service, kinds = operations[0].service, {op.kind for op in operations}
        found = [ref for ref in self._objects.get((account, service, target_id.casefold()), ()) if ref.kind in kinds]
        if found:
            return (RelationStatus.RESOLVED, found[0]) if len(found) == 1 else (RelationStatus.AMBIGUOUS, None)
        results = self._scopes[account]
        if service not in results.services or self._narrowed and service != ENTRA:
            return RelationStatus.NOT_SELECTED, None
        unread = any(self._may_hide(gap.operation, op, target_id)
                     for gap in results.inventory.gaps_of(service) for op in operations)
        return RelationStatus.UNREAD if unread else RelationStatus.ABSENT, None

    def _may_hide(self, label: str | None, op: CollectionOperation, target_id: str) -> bool:
        """Whether a gap is about these objects or what they are in. One about another parent is not."""
        if label is None:
            return True
        key, _, parent = label.partition(':')
        while op.key != key:
            if op.parent is None:
                return False
            op = self._operations[op.parent]
        return op.parent is None or target_id.casefold().startswith(parent.casefold() + '/')
