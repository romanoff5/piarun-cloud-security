"""Azure Public read declarations for the isolated inventory provider."""

from dataclasses import dataclass

from piarun.providers.azure.manifest import EvidenceScope, ReadSpec
from piarun.providers.azure.options import PUBLIC


@dataclass(frozen=True, slots=True)
class CollectionOperation:
    """One stable GET endpoint with a closed projection and optional admitted parent."""

    key: str
    path: str
    version: str
    kind: str
    permission: str
    fields: tuple[str, ...]
    graph: bool = False
    paginated: bool = True
    parent: str | None = None
    query: tuple[tuple[str, str], ...] = ()
    singleton_key: str | None = None
    presence: tuple[str, ...] = ()
    urls: tuple[str, ...] = ()
    singleton_parent_alias: bool = False
    arm_extensions: bool = False

    def request_spec(self, path: str) -> ReadSpec:
        host = PUBLIC.graph_host if self.graph else PUBLIC.arm_host
        audience = PUBLIC.graph_scope if self.graph else PUBLIC.arm_scope
        scope = EvidenceScope.ENTRA_TENANT if self.graph else EvidenceScope.SUBSCRIPTION
        return ReadSpec('GET', host, path, self.version, audience, self.permission, scope,
                        self.fields, self.paginated, supported=True)

    @property
    def service(self) -> str:
        return self.key.partition('.')[0]
