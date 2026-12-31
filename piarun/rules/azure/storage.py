"""Storage account and Blob container rules using management-plane evidence."""

from collections.abc import Iterable
from dataclasses import dataclass
from functools import partial

from piarun.model import CheckedItem, Inventory, Level, Outcome, Resource, RuleText
from piarun.rules.azure._rule import AzureRule, at_id, boolean, enum, field, item, observed


_ACCOUNTS = 'storageaccounts.accounts'
_BLOBS = 'storageaccounts.blob_containers'
_ACCOUNT_KIND = ('storage_account',)
_REFERENCE = 'https://learn.microsoft.com/en-us/rest/api/storagerp/storage-accounts/list'
_BLOB_REF = 'https://learn.microsoft.com/en-us/rest/api/storagerp/blob-containers/list'
_TLS = ('TLS1_0', 'TLS1_1', 'TLS1_2')


@dataclass(frozen=True, slots=True)
class StoragePolicy:
    minimum_tls_version: str | None = None
    require_cmk: bool = False
    disallow_shared_key: bool = False
    disallow_trusted_services_bypass: bool = False

    def __post_init__(self) -> None:
        if self.minimum_tls_version is not None and self.minimum_tls_version not in _TLS:
            raise ValueError('Unrecognized Azure Storage TLS profile')


def _https(resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    state = boolean(field(resource, 'properties.supportsHttpsTrafficOnly'))
    yield item(resource, _ACCOUNTS, observed(state), {'supportsHttpsTrafficOnly': state})


def _tls(policy: StoragePolicy, resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    version = enum(field(resource, 'properties.minimumTlsVersion'), *_TLS)
    minimum = policy.minimum_tls_version
    acceptable = _TLS.index(version) >= _TLS.index(minimum) if version and minimum else None
    yield item(resource, _ACCOUNTS, observed(acceptable), {'minimumTlsVersion': version, 'requiredMinimum': minimum})


def _anonymous(resource: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    parent = resource.ref.within
    account_id = parent[-1] if parent[-2:-1] == _ACCOUNT_KIND else None
    account = at_id(inventory, resource, 'storage_account', account_id)
    allows = boolean(field(account, 'properties.allowBlobPublicAccess')) if account else None
    container = enum(field(resource, 'properties.publicAccess'), 'None', 'Blob', 'Container')
    evidence = {'storageAccountId': account_id, 'allowBlobPublicAccess': allows, 'containerPublicAccess': container}
    yield item(resource, _BLOBS, _anonymous_outcome(allows, container), evidence)


def _anonymous_outcome(account: bool | None, container: str | None) -> Outcome:
    if account is False or container == 'None':
        return Outcome.SECURE
    if account is True and container in {'Blob', 'Container'}:
        return Outcome.INSECURE
    return Outcome.UNKNOWN


def _cmk(resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    key_source = enum(field(resource, 'properties.encryption.keySource'), 'Microsoft.Storage', 'Microsoft.Keyvault')
    outcome = observed(key_source == 'Microsoft.Keyvault' if key_source else None)
    yield item(resource, _ACCOUNTS, outcome, {'keySource': key_source})


def _shared_key(resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    allows = boolean(field(resource, 'properties.allowSharedKeyAccess'))
    yield item(resource, _ACCOUNTS, observed(not allows if allows is not None else None), {'allowSharedKeyAccess': allows})


def _bypass(resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    raw = field(resource, 'properties.networkAcls.bypass')
    choices = tuple(part.strip() for part in raw.split(',')) if isinstance(raw, str) else ()
    recognized = {'AzureServices', 'Logging', 'Metrics', 'None'}
    bounded = tuple(value for value in choices if value in recognized)
    if 'AzureServices' in bounded:
        outcome = Outcome.INSECURE
    else:
        outcome = observed(True if choices and choices == bounded else None)
    yield item(resource, _ACCOUNTS, outcome, {'networkBypass': bounded})


_BASE = (
    AzureRule('azure.storage.non-https-transfer-allowed', 'storageaccounts', Level.WARNING, _ACCOUNT_KIND,
              RuleText('Storage account allows non-HTTPS transfer',
                       'Unencrypted transfer can expose traffic on the network.',
                       'Require secure transfer on the storage account.', (_REFERENCE,)), _https),
    AzureRule('azure.storage.anonymous-blob-container', 'storageaccounts', Level.DANGER, ('blob_container',),
              RuleText('Account and container allow anonymous Blob access',
                       'Anonymous requests can read Blob contents from eligible reachable endpoints.',
                       'Disable anonymous access on the account or make the container private.', (_REFERENCE, _BLOB_REF)),
              _anonymous),
)


def rules(policy: StoragePolicy) -> tuple[AzureRule, ...]:
    configured = list(_BASE)
    if policy.minimum_tls_version:
        configured.append(AzureRule(
            'azure.storage.minimum-tls-below-profile', 'storageaccounts', Level.WARNING, _ACCOUNT_KIND,
            RuleText('Storage account minimum TLS version is below the profile',
                     'Obsolete protocol versions can weaken the transfer channel.',
                     'Set the configured minimum TLS version to the profile threshold.', (_REFERENCE,)),
            partial(_tls, policy)))
    if policy.require_cmk:
        configured.append(AzureRule(
            'azure.storage.customer-managed-key-required', 'storageaccounts', Level.REVIEW, _ACCOUNT_KIND,
            RuleText('Storage account uses a platform-managed key',
                     'The profile requires the organization to manage storage encryption keys.',
                     'Configure the approved customer-managed key.', (_REFERENCE,)), _cmk))
    if policy.disallow_shared_key:
        configured.append(AzureRule(
            'azure.storage.shared-key-allowed', 'storageaccounts', Level.REVIEW, _ACCOUNT_KIND,
            RuleText('Storage account allows shared-key authorization',
                     'Shared keys can grant broad access without a per-principal role assignment.',
                     'Migrate supported clients to Entra authorization and disable shared-key access.', (_REFERENCE,)),
            _shared_key))
    if policy.disallow_trusted_services_bypass:
        configured.append(AzureRule(
            'azure.storage.trusted-services-network-bypass', 'storageaccounts', Level.REVIEW, _ACCOUNT_KIND,
            RuleText('Storage network configuration permits trusted-services bypass',
                     'Trusted service traffic may bypass allowed network selections.',
                     'Review workload dependencies and remove the bypass where the profile prohibits it.',
                     (_REFERENCE,)), _bypass))
    return tuple(configured)
