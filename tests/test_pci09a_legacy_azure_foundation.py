"""Characterize the compatibility adapter without credentials or network access."""

import io
import json
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from ScoutSuite.providers.azure import authentication_strategy as auth
from ScoutSuite.providers.azure.facade import base
from ScoutSuite.providers.base.authentication_strategy import AuthenticationException


TENANT = '00000000-0000-0000-0000-000000000001'
FIRST = '00000000-0000-0000-0000-000000000002'
SECOND = '00000000-0000-0000-0000-000000000003'
CLIENT = '00000000-0000-0000-0000-000000000004'
UNAVAILABLE = '00000000-0000-0000-0000-000000000005'
SYNTHETIC_VALUE = 'fixture-value'
ARM_SCOPE = 'https://management.core.windows.net/.default'


@pytest.mark.parametrize(('mode', 'credential_type', 'expected_tenant'), [
    ('cli', 'AzureCliCredential', TENANT),
    ('user_account', 'UsernamePasswordCredential', TENANT),
    ('user_account_browser', 'DeviceCodeCredential', TENANT),
    ('service_principal', 'ClientSecretCredential', TENANT),
    ('file_auth', 'ClientSecretCredential', SECOND),
    ('msi', 'ManagedIdentityCredential', TENANT),
])
def test_legacy_mode_selects_expected_credential(mode, credential_type, expected_tenant):
    with io.StringIO(json.dumps({
        'tenantId': SECOND, 'clientId': CLIENT, 'clientSecret': SYNTHETIC_VALUE,
    })) as auth_input:
        selected = auth_input if mode == 'file_auth' else True
        credential = Mock(spec_set=['get_token'])
        constructors = {
            name: Mock(return_value=credential)
            for name in ('AzureCliCredential', 'UsernamePasswordCredential', 'DeviceCodeCredential',
                         'ClientSecretCredential', 'ManagedIdentityCredential')
        }
        with patch.multiple(auth, **constructors):
            result = auth.AzureAuthenticationStrategy().authenticate(
                **{mode: selected}, tenant_id=TENANT, subscription_id=FIRST, client_id=CLIENT,
                client_secret=SYNTHETIC_VALUE, username='fixture@example.invalid',
                password=SYNTHETIC_VALUE, programmatic_execution=True,
            )

    invoked = {name for name, constructor in constructors.items() if constructor.called}
    assert invoked == {credential_type}
    assert constructors[credential_type].call_count == 1
    credential.get_token.assert_called_once_with(ARM_SCOPE)
    assert result.get_credentials() is credential
    assert result.get_tenant_id() == expected_tenant
    assert result.default_subscription_id == FIRST


@pytest.mark.parametrize('selection', [{}, {'user_account': True}, {'service_principal': True}])
def test_legacy_programmatic_sign_in_rejects_missing_inputs(selection):
    with pytest.raises(AuthenticationException):
        auth.AzureAuthenticationStrategy().authenticate(**selection, programmatic_execution=True)


@pytest.fixture
def subscription_listing(monkeypatch):
    subscriptions = [SimpleNamespace(subscription_id=sub_id) for sub_id in (FIRST, SECOND)]
    listing = Mock(spec_set=['list'])
    listing.list.side_effect = lambda: iter(subscriptions)
    constructor = Mock(return_value=SimpleNamespace(subscriptions=listing))
    monkeypatch.setattr(base, 'SubscriptionClient', constructor)
    return subscriptions


@pytest.mark.parametrize(('options', 'expected'), [
    ({}, [FIRST]),
    ({'subscription_ids': [SECOND]}, [SECOND]),
    ({'all_subscriptions': True}, [FIRST, SECOND]),
])
def test_legacy_scope_with_visible_subscriptions(subscription_listing, options, expected):
    credentials = auth.AzureCredentials(object(), tenant_id=TENANT)
    facade = base.AzureFacade(credentials, programmatic_execution=True, **options)

    assert [entry.subscription_id for entry in facade.subscription_list] == expected


def test_legacy_scope_rejects_a_requested_subscription_outside_visible_list(subscription_listing):
    credentials = auth.AzureCredentials(object(), tenant_id=TENANT)
    with pytest.raises(AuthenticationException, match=UNAVAILABLE):
        base.AzureFacade(credentials, subscription_ids=[FIRST, UNAVAILABLE], programmatic_execution=True)


def test_legacy_scope_rejects_empty_subscription_inventory(subscription_listing):
    subscription_listing.clear()
    credentials = auth.AzureCredentials(object(), tenant_id=TENANT)
    with pytest.raises(AuthenticationException):
        base.AzureFacade(credentials, all_subscriptions=True, programmatic_execution=True)
