"""The boundary between raw Kubernetes resource lists and the approved fields."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, Protocol
from urllib.parse import urlencode

from piarun.providers.kubernetes.capabilities import ApiResource
from piarun.providers.kubernetes.rbac import collection_path


PAGE_SIZE = 250
LabelCoverage = frozenset[str] | Literal['all'] | None


@dataclass(frozen=True, slots=True)
class ListRequest:
    resource: ApiResource
    namespace: str | None
    continuation: str | None = None

    @property
    def path(self) -> str:
        return collection_path(self.resource, self.namespace)

    @property
    def query(self) -> str:
        parameters = {'limit': str(PAGE_SIZE)}
        if self.continuation is not None:
            parameters['continue'] = self.continuation
        return urlencode(parameters)


@dataclass(frozen=True, slots=True)
class ProjectedPage:
    """Projected list page. Unspecified label coverage does not attest to any key."""

    items: tuple[Mapping[str, object], ...]
    resource_version: str
    continuation: str | None = None
    complete: bool = True
    label_coverage: LabelCoverage = None


def valid_label_coverage(coverage: object) -> bool:
    return coverage is None or (type(coverage) is str and coverage == 'all') or (
        type(coverage) is frozenset and all(type(key) is str and key and key.isprintable() for key in coverage)
    )


class ProjectedListReader(Protocol):
    @property
    def account_id(self) -> str:
        """The stable identity of the explicitly selected cluster served by this reader."""

    @property
    def origin(self) -> str:
        """The immutable approved Kubernetes HTTPS origin of the projected cluster."""

    async def read_page(self, request: ListRequest) -> ProjectedPage:
        """Read one page in this scan's scope and return the approved fields only.

        Preserve the snapshot and continuation, and mark incomplete projection or propagate a sanitized
        SessionError. Absent approved fields in complete evidence mean observed absence. Never return, keep or
        log a raw object, and never fall back to metadata only.
        """
