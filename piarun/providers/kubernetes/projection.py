"""An explicit upstream field-projection boundary for Kubernetes resource lists."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import urlencode

from piarun.providers.kubernetes.capabilities import ApiResource
from piarun.providers.kubernetes.rbac import collection_path


PAGE_SIZE = 250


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
    """Only approved fields, projected before receipt. A missing continuation terminates the list."""

    items: tuple[Mapping[str, object], ...]
    resource_version: str
    continuation: str | None = None
    complete: bool = True


class ProjectedListReader(Protocol):
    @property
    def account_id(self) -> str:
        """The stable identity of the explicitly selected cluster served by this reader."""

    @property
    def origin(self) -> str:
        """The immutable approved Kubernetes HTTPS origin of the projected cluster."""

    async def read_page(self, request: ListRequest) -> ProjectedPage:
        """Read one page from a separately approved projection in this scan's scope.

        Apply the projection before transferring data to the scanner, preserve the snapshot and continuation,
        and mark incomplete projection or propagate a sanitized SessionError. Absent approved fields in
        complete evidence mean observed absence. Raw Kubernetes lists and metadata fallbacks are prohibited.
        """
