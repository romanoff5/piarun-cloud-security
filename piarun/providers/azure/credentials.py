"""Explicit Azure Identity SDK integration, confined to an owned async handle."""

import asyncio
from asyncio import get_running_loop
from collections.abc import Callable
from os import environ
from sys import platform
from typing import Protocol

from piarun.providers.azure.options import (
    PUBLIC, AzureError, CredentialMode, CredentialOptions, Identity, validate_credential,
)


class AccessToken(Protocol):
    token: str


class TokenCredential(Protocol):
    async def get_token(self, scope: str, **kwargs: str) -> AccessToken: ...
    async def close(self) -> None: ...


CredentialFactory = Callable[[Identity], TokenCredential]
_MANAGED_IDENTITY_OVERRIDES = frozenset({
    'IDENTITY_ENDPOINT', 'IDENTITY_HEADER', 'IDENTITY_SERVER_THUMBPRINT', 'IMDS_ENDPOINT',
    'MSI_ENDPOINT', 'MSI_SECRET', 'AZURE_POD_IDENTITY_AUTHORITY_HOST', 'AZURE_FEDERATED_TOKEN_FILE',
})


def sdk_credential(identity: Identity) -> TokenCredential:
    """Construct only the requested Azure Identity credential after validation."""
    mode = identity.mode
    if mode == CredentialMode.MANAGED_IDENTITY and not _MANAGED_IDENTITY_OVERRIDES.isdisjoint(environ):
        raise AzureError('managed_identity_environment_unsupported')
    if mode == CredentialMode.CLI and platform == 'win32':
        if not isinstance(get_running_loop(), getattr(asyncio, 'ProactorEventLoop', ())):
            raise AzureError('cli_event_loop_unsupported')
    from azure.core.pipeline.transport import AioHttpTransport
    from azure.identity import aio

    if mode == CredentialMode.CLI:
        return aio.AzureCliCredential(tenant_id=identity.tenant_id)
    client = {'client_id': identity.client_id} if identity.client_id is not None else {}
    if mode == CredentialMode.MANAGED_IDENTITY:
        return aio.ManagedIdentityCredential(transport=AioHttpTransport(use_env_settings=False), **client)
    if mode in (CredentialMode.SERVICE_PRINCIPAL, CredentialMode.AUTH_INPUT):
        return aio.ClientSecretCredential(tenant_id=identity.tenant_id, client_id=identity.client_id,
                                          client_secret=identity.client_secret, authority=PUBLIC.authority,
                                          transport=AioHttpTransport(use_env_settings=False))
    raise AzureError('credential_compatibility_only')


class AzureCredential:
    """A validated identity with no implicit fallback or persistent token cache."""

    def __init__(self, options: CredentialOptions, *, factory: CredentialFactory = sdk_credential):
        self._initialize(validate_credential(options), factory)

    @classmethod
    def _from_identity(cls, identity: Identity, factory: CredentialFactory) -> 'AzureCredential':
        credential = cls.__new__(cls)
        credential._initialize(identity, factory)
        return credential

    def _initialize(self, identity: Identity, factory: CredentialFactory) -> None:
        self._identity = identity
        self._factory = factory
        self._handle: TokenCredential | None = None
        self._closed = False

    @property
    def tenant_id(self) -> str:
        return self._identity.tenant_id

    @property
    def tenant_bound(self) -> bool:
        return self._identity.mode != CredentialMode.MANAGED_IDENTITY

    def _open(self) -> TokenCredential:
        if self._closed:
            raise AzureError('credential_closed')
        if self._handle is None:
            try:
                self._handle = self._factory(self._identity)
            except AzureError as error:
                if error.code in {'managed_identity_environment_unsupported', 'cli_event_loop_unsupported'}:
                    raise
            except Exception:
                pass
            if self._handle is None:
                raise AzureError('credential_unavailable')
        return self._handle

    async def authorization(self, audience: str) -> str:
        if audience not in (PUBLIC.arm_scope, PUBLIC.graph_scope):
            raise AzureError('invalid_token_audience')
        handle = self._open()
        token = None
        arguments = {'tenant_id': self.tenant_id} if self._identity.mode == CredentialMode.CLI else {}
        try:
            token = (await handle.get_token(audience, **arguments)).token
        except Exception:
            pass
        if not isinstance(token, str) or not token or any(not 33 <= ord(char) <= 126 for char in token):
            raise AzureError('authentication_failed')
        return 'Bearer ' + token

    async def aclose(self) -> None:
        self._closed = True
        handle, self._handle = self._handle, None
        if handle is None:
            return
        try:
            await handle.close()
        except Exception:
            pass
        else:
            return
        raise AzureError('credential_close_failed')