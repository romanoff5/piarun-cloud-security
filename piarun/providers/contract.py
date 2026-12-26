"""The contract of a provider. tests/contract/provider_suite.py checks it."""
from __future__ import annotations

from collections.abc import AsyncGenerator, Mapping
import dataclasses
from typing import Protocol

from piarun.model import GLOBAL, Gap, Resource, Setting


@dataclasses.dataclass(frozen=True, slots=True)
class Selection:
    """What to read. No Regions means all of them."""

    services: frozenset[str]
    regions: frozenset[str] = frozenset()

    def includes(self, region: str) -> bool:
        """What has no Region is always read."""
        return not self.regions or region == GLOBAL or region in self.regions


class Provider(Protocol):
    @property
    def permissions(self) -> Mapping[str, frozenset[str]]:
        """Every service that it knows, with the read permissions that collecting it needs."""

    def collect(self, selection: Selection, parallel: int) -> AsyncGenerator[Resource | Setting | Gap, None]:
        """A stream of what was found and what could not be read, in any order.

        - It sends requests for selected services and Regions only, and at most `parallel` at the same time.
        - A refused, failed or incomplete answer is a gap of its service, and so is a service that it does not know. No failure
          ends the stream or another service.
        - Cancellation is not a failure: it ends the stream at once with asyncio.CancelledError.
        - When the stream ends, is cancelled or is closed early, no request is running any more.
        """
