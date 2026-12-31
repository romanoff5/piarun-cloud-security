"""Every reviewed Azure read in one catalogue, and what a set of rules needs beyond it."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from piarun.model import Gap, GapStatus, Place
from piarun.providers.azure.collectors import (
    appservice, compute, defender, keyvault, monitor, mysql, network, postgresql, sql, storage,
)
from piarun.providers.azure.collectors.catalog import IDENTITY_CATALOG, CollectorCatalog
from piarun.rules import SERVICE, Rule


ENTRA = 'aad'  # The only service that belongs to the tenant and to no subscription.

_WITH_GAPS = (appservice, defender, keyvault, monitor, mysql, postgresql, sql)
_WITHOUT_GAPS = (compute, network, storage)

AZURE_CATALOG = CollectorCatalog(
    (*IDENTITY_CATALOG.operations, *(op for module in (*_WITH_GAPS, *_WITHOUT_GAPS) for op in module.OPERATIONS)),
    gaps=(*IDENTITY_CATALOG.gaps, *(gap for module in _WITH_GAPS for gap in module.GAPS)),
    optional=IDENTITY_CATALOG.optional,
)


@dataclass(frozen=True, slots=True)
class OperationRecord:
    """A declared read of a selected service. enabled: False for an optional read that was not asked for."""

    key: str
    version: str
    permission: str
    enabled: bool


def operation_records(catalog: CollectorCatalog, services: Iterable[str],
                      enabled: frozenset[str]) -> tuple[OperationRecord, ...]:
    """What an assessment declares to read, with the API versions that its evidence comes from."""
    wanted, blocked = frozenset(services), catalog.optional - enabled
    return tuple(OperationRecord(op.key, op.version, op.permission, op.key not in blocked)
                 for op in sorted(catalog.operations, key=lambda op: op.key) if op.service in wanted)


def kinds_read(catalog: CollectorCatalog, reads: Iterable[tuple[str, str]] | None = None) -> frozenset[tuple[str, str]]:
    """(service, kind) of every object that the catalogue reads completely.

    reads: (key, version) of the reads that evidence really comes from. A kind with another read is left out.
    """
    made = None if reads is None else frozenset(reads)
    missing = {(op.service, op.kind) for op in catalog.operations if made is not None and (op.key, op.version) not in made}
    return frozenset((op.service, op.kind) for op in catalog.operations) - missing


def undeclared_evidence(scope: Place, rules: Iterable[Rule], declared: frozenset[tuple[str, str]]) -> Iterator[Gap]:
    """A gap for each kind that a rule decides about and that is not in declared, as (service, kind).

    Without it, such a rule has no subjects and looks as if there were nothing to check.
    """
    for service, kind in sorted({(rule.service, kind) for rule in rules for kind in rule.kinds if kind != SERVICE}):
        if (service, kind) not in declared:
            place = Place(scope.provider, scope.account, service, partition=scope.partition)
            yield Gap(place, GapStatus.UNSUPPORTED, 'azure_rule_evidence_undeclared', f'{service}.{kind}')
