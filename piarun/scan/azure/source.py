"""Where the evidence of an assessment comes from: one credential, the declared reads and their I/O."""

from dataclasses import dataclass, field

from piarun.providers.azure.collectors.provider import AzureCollectorProvider, CollectorDependencies, CollectorOptions
from piarun.providers.azure.evidence import Subscription
from piarun.providers.azure.options import CredentialMode, CredentialOptions, validate_credential
from piarun.scan.azure.catalogue import AZURE_CATALOG


@dataclass(frozen=True, slots=True)
class AzureSource:
    """Creates one provider for each stream. No provider shares a token or a connection with another."""

    credential: CredentialOptions = field(repr=False)
    options: CollectorOptions = CollectorOptions(AZURE_CATALOG)
    dependencies: CollectorDependencies = field(default=CollectorDependencies(), repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, 'credential', _reusable(self.credential))

    def provider(self, account: Subscription) -> AzureCollectorProvider:
        return AzureCollectorProvider(account, self.credential, self.options, dependencies=self.dependencies)


def _reusable(credential: CredentialOptions) -> CredentialOptions:
    """Refuses what cannot be used before anything is read. A stream can be read once, and every subscription needs its identity."""
    identity = validate_credential(credential)
    if credential.mode is not CredentialMode.AUTH_INPUT:
        return credential
    return CredentialOptions(CredentialMode.SERVICE_PRINCIPAL, identity.tenant_id, identity.client_id,
                             identity.client_secret, cloud=credential.cloud)
