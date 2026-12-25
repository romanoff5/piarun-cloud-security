"""Synthetic Azure storage accounts and Google Cloud buckets, built with the model classes of the providers' SDKs."""
from types import SimpleNamespace
from unittest.mock import Mock


def azure_storage_account(name, https_only=True, default_action='Deny'):
    from azure.mgmt.storage.models import Encryption, NetworkRuleSet, StorageAccount
    account = StorageAccount(location='westeurope', tags={'env': 'synthetic'}, enable_https_traffic_only=https_only)
    # The service fills these fields; the SDK sends none of them.
    account.id = f'/subscriptions/s/resourceGroups/rg/providers/Microsoft.Storage/storageAccounts/{name}'
    account.name = name
    account.network_rule_set = NetworkRuleSet(default_action=default_action, bypass='AzureServices')
    account.encryption = Encryption(key_source='Microsoft.Keyvault')
    return account


def gcp_bucket(name, versioning=True):
    from google.cloud.storage import Bucket
    bucket = Bucket(Mock(project='synthetic-project'), name)
    bucket._properties = {
        'id': name, 'name': name, 'projectNumber': '1', 'location': 'EU', 'storageClass': 'STANDARD',
        'timeCreated': '2026-01-01T00:00:00.000Z', 'versioning': {'enabled': versioning},
        'logging': {'logBucket': 'logs', 'logObjectPrefix': name},
        'iamConfiguration': {'publicAccessPrevention': 'inherited', 'uniformBucketLevelAccess': {'enabled': True}}}
    policy = SimpleNamespace(_bindings=[{'role': 'roles/storage.objectViewer', 'members': ['user:owner@example.com']}])
    bucket.get_iam_policy = lambda: policy
    return bucket
