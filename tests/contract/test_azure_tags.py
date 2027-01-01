"""Tags of Azure infrastructure: read wherever Azure has them, without the values of tags that are named like a secret."""
import asyncio

import pytest

from piarun.model import GapStatus
from piarun.scan.azure import AZURE_CATALOG
from tests.contract.azure_bridge_harness import FIRST, Cloud, arm_id, assess, record


SERVICES = ('keyvault', 'network', 'storageaccounts', 'virtualmachines')
WITHOUT = {'network.subnets', 'network.security_rules', 'storageaccounts.blob_services', 'storageaccounts.blob_containers'}
OPERATIONS = {op.key: op for op in AZURE_CATALOG.operations if op.service in SERVICES}
TAGS = {'owner': 'owner@example.com', 'cost-centre': '<b>42</b>'}
STORAGE = 'Microsoft.Storage/storageAccounts'


def collected(cloud, service):
    results, = asyncio.run(assess(cloud, {service})).scopes
    return results


def add(cloud, operation, **fields):
    """One object that the list of this read answers, below a parent if it has one. Returns its identifier."""
    if operation.parent is None:
        kind = operation.path.rpartition('/providers/')[2]
        identity = arm_id(FIRST, kind, 'one')
        cloud.put(FIRST, kind, record(identity, properties={}, **fields))
        return identity
    listed = add(cloud, OPERATIONS[operation.parent]) + operation.path.removeprefix('{parent}')
    cloud.replies[listed] = [record(f'{listed}/one', properties={}, **fields)]
    return f'{listed}/one'


def storage_account(**fields):
    cloud = Cloud().put(FIRST, STORAGE, record(arm_id(FIRST, STORAGE, 'one'), properties={}, **fields))
    results = collected(cloud, 'storageaccounts')
    account, = results.inventory.of_kind('storageaccounts', ('storage_account',))
    return account, {(gap.status, gap.reason) for gap in results.inventory.gaps}


def test_only_types_without_tags_leave_them_out():
    assert {key for key, operation in OPERATIONS.items() if 'tags' not in operation.fields} == WITHOUT


@pytest.mark.parametrize('key', sorted(OPERATIONS.keys() - WITHOUT))
def test_every_tagged_object_keeps_its_tags(key):
    operation, cloud = OPERATIONS[key], Cloud()
    identity = add(cloud, operation, tags=TAGS)
    found, = (one for one in collected(cloud, operation.service).inventory.resources if one.ref.id == identity)
    assert (found.ref.kind, dict(found.tags)) == (operation.kind, TAGS)


def test_a_tag_that_is_named_like_a_secret_is_left_out():
    secret = dict.fromkeys(('Client-Secret', 'connectionString', 'Password', 'db-password',
                            'sas', 'accountkey', 'app_clientSecret', 'infrastructure.api-key',
                            'sasToken', 'storageSasToken', 'dbClientSecretValue'), 'planted')
    ordinary = {**TAGS, 'password-rotation-date': '2026-12-31', 'public-key-owner': 'Synthetic',
                'key': 'synthetic', 'sas-token-expiry': '2027-01-01', 'client-secret-owner': 'Synthetic'}
    account, _ = storage_account(tags={**ordinary, **secret})
    assert dict(account.tags) == ordinary and 'planted' not in repr(account)


@pytest.mark.parametrize(('fields', 'tags'), [({}, None), ({'tags': None}, None), ({'tags': {}}, {})])
def test_no_tags_are_no_gap(fields, tags):
    account, gaps = storage_account(**fields)
    assert (account.tags if account.tags is None else dict(account.tags)) == tags
    assert gaps == set()


@pytest.mark.parametrize(('tags', 'kept'), [({'owner': 'a', 'number': 5}, {'owner': 'a'}), (['owner'], None)])
def test_malformed_tags_are_a_gap(tags, kept):
    account, gaps = storage_account(tags=tags)
    assert (account.tags if account.tags is None else dict(account.tags)) == kept
    assert {status for status, _ in gaps} == {GapStatus.PARTIAL}
