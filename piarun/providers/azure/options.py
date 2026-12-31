"""Explicit Azure Public identity and subscription selection options."""

from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import Enum
import json
import re
from typing import IO


_ID = re.compile(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}')
_AUTH_INPUT_BYTES = 64 * 1024
_AUTH_FIELDS = {'tenantId', 'clientId', 'clientSecret'}


class AzureError(Exception):
    """A stable Azure error code safe for diagnostics."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class AzurePublic:
    name: str = 'AzurePublic'
    authority: str = 'login.microsoftonline.com'
    arm_host: str = 'management.azure.com'
    graph_host: str = 'graph.microsoft.com'
    arm_scope: str = 'https://management.azure.com/.default'
    graph_scope: str = 'https://graph.microsoft.com/.default'


PUBLIC = AzurePublic()


class CredentialMode(Enum):
    CLI = 'cli'
    DEVICE_CODE = 'device_code'
    SERVICE_PRINCIPAL = 'service_principal'
    AUTH_INPUT = 'auth_input'
    MANAGED_IDENTITY = 'managed_identity'
    USERNAME_PASSWORD = 'username_password'


@dataclass(frozen=True, slots=True, repr=False)
class CredentialOptions:
    mode: CredentialMode | None = None
    tenant_id: str | None = field(default=None, repr=False)
    client_id: str | None = field(default=None, repr=False)
    client_secret: str | None = field(default=None, repr=False)
    auth_input: IO[str] | IO[bytes] | None = field(default=None, repr=False)
    cloud: str = field(default=PUBLIC.name, repr=False)
    allow_interaction: bool = False


@dataclass(frozen=True, slots=True)
class Identity:
    mode: CredentialMode
    tenant_id: str = field(repr=False)
    client_id: str | None = field(default=None, repr=False)
    client_secret: str | None = field(default=None, repr=False)


def identifier(value: object, code: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise AzureError(code)
    return value


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('duplicate_json_key')
    return result


def _auth_parameters(stream: IO[str] | IO[bytes] | None) -> dict:
    parameters = None
    try:
        if stream is not None:
            data = stream.read(_AUTH_INPUT_BYTES + 1)
            raw = data.encode('utf-8') if isinstance(data, str) else data
            if isinstance(raw, bytes) and len(raw) <= _AUTH_INPUT_BYTES:
                parameters = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object)
    except Exception:
        parameters = None
    if not isinstance(parameters, dict) or set(parameters) != _AUTH_FIELDS:
        raise AzureError('invalid_auth_input')
    return parameters


def _secret(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AzureError('invalid_client_secret')
    return value


def _validate_mode_inputs(options: CredentialOptions, mode: CredentialMode) -> None:
    if options.auth_input is not None and mode != CredentialMode.AUTH_INPUT:
        raise AzureError('conflicting_credential_inputs')
    if options.client_secret is not None and mode != CredentialMode.SERVICE_PRINCIPAL:
        raise AzureError('conflicting_credential_inputs')
    if options.client_id is not None and mode in (CredentialMode.CLI, CredentialMode.AUTH_INPUT):
        raise AzureError('conflicting_credential_inputs')


def _stream_identity(options: CredentialOptions) -> Identity:
    parameters = _auth_parameters(options.auth_input)
    tenant = identifier(parameters['tenantId'], 'invalid_tenant_id')
    if options.tenant_id is not None:
        expected = identifier(options.tenant_id, 'invalid_tenant_id')
        if tenant.casefold() != expected.casefold():
            raise AzureError('credential_tenant_mismatch')
    return Identity(CredentialMode.AUTH_INPUT, tenant, identifier(parameters['clientId'], 'invalid_client_id'),
                    _secret(parameters['clientSecret']))


def validate_credential(options: CredentialOptions) -> Identity:
    mode = options.mode
    if options.cloud != PUBLIC.name:
        raise AzureError('unsupported_cloud')
    if not isinstance(mode, CredentialMode):
        raise AzureError('explicit_credential_required')
    _validate_mode_inputs(options, mode)
    if mode == CredentialMode.USERNAME_PASSWORD:
        raise AzureError('credential_compatibility_only')
    if mode == CredentialMode.AUTH_INPUT:
        return _stream_identity(options)
    tenant = identifier(options.tenant_id, 'invalid_tenant_id')
    if mode == CredentialMode.DEVICE_CODE:
        code = 'device_code_unsupported' if options.allow_interaction is True else 'interaction_required'
        raise AzureError(code)
    client = options.client_id
    if client is not None or mode == CredentialMode.SERVICE_PRINCIPAL:
        client = identifier(client, 'invalid_client_id')
    secret = _secret(options.client_secret) if mode == CredentialMode.SERVICE_PRINCIPAL else None
    return Identity(mode, tenant, client, secret)

@dataclass(frozen=True, slots=True)
class SubscriptionScope:
    """One named tenant with either explicit subscription IDs or all-visible selection."""

    tenant_id: str = field(repr=False)
    requested: Iterable[str] = field(default=(), repr=False)
    all_visible: bool = False

    def __post_init__(self) -> None:
        identifier(self.tenant_id, 'invalid_tenant_id')
        if isinstance(self.requested, (str, bytes)) or not isinstance(self.requested, Iterable):
            raise AzureError('invalid_subscription_scope')
        values = sorted({identifier(item, 'invalid_subscription_id') for item in self.requested})
        by_id = {value.casefold(): value for value in reversed(values)}
        if not isinstance(self.all_visible, bool) or bool(by_id) == self.all_visible:
            raise AzureError('invalid_subscription_scope')
        object.__setattr__(self, 'requested', tuple(by_id[key] for key in sorted(by_id)))