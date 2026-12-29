"""Synthetic kubeconfig selection and early rejection contracts."""

import asyncio
import base64
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, Mock

import pytest
import yaml

from piarun.model import Place
from piarun.providers.kubernetes import session
from piarun.providers.kubernetes.auth import ClusterTarget, Credentials, SessionError


ORIGIN = 'https://primary.invalid'
CA = '-----BEGIN CERTIFICATE-----\nsynthetic-placeholder\n-----END CERTIFICATE-----\n'
TOKEN = 'synthetic-canary-token'
TARGET = ClusterTarget('assigned-account', 'selected-context', ORIGIN)


def encoded(pem=CA):
    return base64.b64encode(pem.encode()).decode()


@pytest.fixture
def config():
    return {
        'apiVersion': 'v1', 'kind': 'Config', 'current-context': 'ignored-context',
        'contexts': [
            {'name': TARGET.context, 'context': {'cluster': 'one', 'user': 'first', 'namespace': 'unrelated'}},
            {'name': 'ignored-context', 'context': {'cluster': 'other', 'user': 'second'}},
        ],
        'clusters': [
            {'name': 'one', 'cluster': {'server': ORIGIN + ':443/', 'certificate-authority-data': encoded()}},
            {'name': 'other', 'cluster': {'server': 'https://other.invalid', 'certificate-authority-data': encoded()}},
        ],
        'users': [
            {'name': 'first', 'user': {'token': TOKEN}},
            {'name': 'second', 'user': {'exec': {'command': 'never-invoke'}}},
        ],
    }


def serialized(config):
    return yaml.safe_dump(config).encode('utf-8')


async def enter(target, document, **limits):
    async with session.open_session(target, document, **limits) as opened:
        return opened.account


def reject(monkeypatch, document, code, target=TARGET, **limits):
    start = Mock(side_effect=AssertionError('rejected input reached SDK construction'))
    monkeypatch.setattr(session, '_sdk', start)
    with pytest.raises(SessionError) as caught:
        asyncio.run(enter(target, document, **limits))
    assert caught.value.code == code
    assert caught.value.__context__ is None
    assert TOKEN not in str(caught.value)
    start.assert_not_called()


def test_context_overrides_current_context_without_file_writes(config, monkeypatch, tmp_path):
    transport = Mock(close=AsyncMock())
    start = Mock(return_value=transport)
    monkeypatch.setattr(session, '_sdk', start)
    selected = tmp_path / 'approved.yaml'
    selected.write_bytes(serialized(config))
    snapshot = selected.read_bytes()
    monkeypatch.setenv('KUBECONFIG', str(tmp_path / 'never-read'))

    assert asyncio.run(enter(TARGET, snapshot)) == Place('kubernetes', 'assigned-account')
    target, material, parallel = start.call_args.args
    assert (target.origin, material.token, parallel) == (ORIGIN, TOKEN, 1)
    assert TOKEN not in repr(material)
    assert selected.read_bytes() == snapshot and list(tmp_path.iterdir()) == [selected]
    transport.close.assert_awaited_once()


@pytest.mark.parametrize('bad_document', [None, b'', b'token: [synthetic-canary-token', b'\xff', b'x: &a [*a]',
                                         b'kind: Config\nkind: Config\napiVersion: v1', b'a: ' * 400000])
def test_malformed_or_implicit_kubeconfig_is_rejected(monkeypatch, bad_document):
    monkeypatch.setenv('KUBECONFIG', 'never-read')
    monkeypatch.setenv('KUBERNETES_SERVICE_HOST', 'ambient.invalid')
    reject(monkeypatch, bad_document, 'invalid_kubeconfig')


def test_unknown_context_does_not_fall_back(config, monkeypatch):
    target = ClusterTarget('assigned-account', 'not-listed', ORIGIN)
    reject(monkeypatch, serialized(config), 'unknown_context', target)


@pytest.mark.parametrize('section', ['contexts', 'clusters', 'users'])
def test_ambiguous_named_entries_are_rejected(config, monkeypatch, section):
    config[section].append({'name': config[section][0]['name'], **{
        key: dict(value) for key, value in config[section][0].items() if key != 'name'
    }})
    reject(monkeypatch, serialized(config), 'ambiguous_context')


def test_invalid_selected_reference_is_rejected(config, monkeypatch):
    config['contexts'][0]['context']['user'] = 'unlisted-user'
    reject(monkeypatch, serialized(config), 'invalid_reference')


@pytest.mark.parametrize('case', [
    ('cluster', 'server', 'https://different.invalid', 'cluster_mismatch'),
    ('cluster', 'server', 'http://primary.invalid', 'invalid_target'),
    ('cluster', 'server', 'https://token@primary.invalid', 'invalid_target'),
    ('cluster', 'server', 'https://primary.invalid/route', 'invalid_target'),
    ('cluster', 'insecure-skip-tls-verify', True, 'unsupported_kubeconfig'),
    ('cluster', 'tls-server-name', 'other.invalid', 'unsupported_kubeconfig'),
    ('cluster', 'proxy-url', 'https://proxy.invalid', 'unsupported_kubeconfig'),
    ('cluster', 'certificate-authority', 'never-read', 'unsupported_kubeconfig'),
    ('cluster', 'certificate-authority-data', '!', 'invalid_tls_configuration'),
    ('user', 'exec', {'command': 'never-invoke'}, 'unsupported_authentication'),
    ('user', 'auth-provider', {'name': 'never-load'}, 'unsupported_authentication'),
    ('user', 'tokenFile', 'never-read', 'unsupported_authentication'),
    ('user', 'username', TOKEN, 'unsupported_authentication'),
    ('user', 'token', None, 'invalid_credentials'),
    ('user', 'token', 'token\r\nheader', 'invalid_credentials'),
    ('user', 'client-key', 'never-read', 'unsupported_authentication'),
    ('user', 'client-key-data', encoded(), 'invalid_credentials'),
])
def test_rejected_fields_never_open_client(config, monkeypatch, case):
    profile, key, value, code = case
    section = 'clusters' if profile == 'cluster' else 'users'
    config[section][0][profile][key] = value
    reject(monkeypatch, serialized(config), code)


@pytest.mark.parametrize(('command', 'args'), (
    ('aws', ['eks', 'get-token', '--cluster-name', 'synthetic']),
    ('kubelogin', ['get-token', '--login', 'azurecli']),
    ('gke-gcloud-auth-plugin', []),
), ids=('eks', 'aks', 'gke'))
def test_managed_kubeconfig_exec_requires_a_separately_approved_auth_path(config, monkeypatch, command, args):
    config['users'][0]['user'] = {'exec': {
        'apiVersion': 'client.authentication.k8s.io/v1beta1', 'command': command, 'args': args,
    }}
    reject(monkeypatch, serialized(config), 'unsupported_authentication')


@pytest.mark.parametrize(('credential', 'code'), [
    (Credentials(CA), 'invalid_credentials'),
    (Credentials(CA, client_cert=b'only-cert'), 'invalid_credentials'),
    (Credentials(CA, token=TOKEN, expires_at=datetime(2020, 1, 1, tzinfo=timezone.utc)), 'expired_credentials'),
    (Credentials(CA, token=TOKEN, expires_at=datetime(2030, 1, 1)), 'invalid_credentials'),
])
def test_rejected_explicit_credentials_do_not_open_client(monkeypatch, credential, code):
    reject(monkeypatch, credential, code)


def test_explicit_scoped_token_is_accepted(monkeypatch):
    start = Mock(return_value=Mock(close=AsyncMock()))
    monkeypatch.setattr(session, '_sdk', start)
    credentials = Credentials(CA, token=TOKEN, expires_at=datetime.now(timezone.utc) + timedelta(minutes=5))
    assert asyncio.run(enter(TARGET, credentials, parallel=2)) == Place('kubernetes', TARGET.account_id)
    start.assert_called_once_with(TARGET, credentials, 2)


@pytest.mark.parametrize('limits', [{'parallel': False}, {'parallel': 0}, {'timeout': float('nan')}, {'timeout': 0}])
def test_invalid_client_limits_do_not_open_client(monkeypatch, limits):
    reject(monkeypatch, Credentials(CA, token=TOKEN), 'invalid_limits', **limits)
