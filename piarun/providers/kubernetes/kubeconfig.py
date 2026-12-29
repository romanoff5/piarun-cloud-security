"""Read only the caller's authorized kubeconfig bytes and explicitly selected entries."""

from __future__ import annotations

import base64

import yaml
from yaml.events import AliasEvent

from piarun.providers.kubernetes.auth import ClusterTarget, Credentials, SessionError, https_origin


_MAX_CONFIG_BYTES = 1024 * 1024
_MAX_YAML_DEPTH = 16


class _ExplicitConfig(yaml.SafeLoader):
    _depth = 0

    def compose_node(self, parent, index):
        event = self.peek_event()
        if isinstance(event, AliasEvent) or event.anchor is not None or self._depth >= _MAX_YAML_DEPTH:
            raise SessionError('invalid_kubeconfig')
        self._depth += 1
        try:
            return super().compose_node(parent, index)
        finally:
            self._depth -= 1

    def construct_mapping(self, node, deep=False):
        pairs = self.construct_pairs(node, deep)
        names = [name for name, _ in pairs if isinstance(name, str)]
        if len(set(names)) != len(pairs):
            raise SessionError('invalid_kubeconfig')
        return dict(pairs)


def selected_credentials(document: bytes, target: ClusterTarget) -> Credentials:
    """Resolve one context without invoking SDK loaders, reading paths or running plugins."""
    config = _load(document)
    context = _entries(config.get('contexts'), 'context').get(target.context)
    if context is None:
        raise SessionError('unknown_context')
    cluster = _select(config, context, 'clusters', 'cluster')
    user = _select(config, context, 'users', 'user')
    ca = _trust(cluster, target)
    return _credentials(ca, user)


def _load(document: bytes) -> dict:
    if not isinstance(document, bytes) or not 0 < len(document) <= _MAX_CONFIG_BYTES:
        raise SessionError('invalid_kubeconfig')
    try:
        config = yaml.load(document.decode('utf-8-sig'), Loader=_ExplicitConfig)
    except (yaml.YAMLError, UnicodeError, ValueError, OverflowError):
        config = None
    if not isinstance(config, dict) or config.get('kind') != 'Config' or config.get('apiVersion') != 'v1':
        raise SessionError('invalid_kubeconfig')
    return config


def _entries(entries: object, section: str) -> dict:
    if not isinstance(entries, list):
        raise SessionError('invalid_kubeconfig')
    found = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise SessionError('invalid_kubeconfig')
        name, value = entry.get('name'), entry.get(section)
        if not isinstance(name, str) or not name.strip() or not isinstance(value, dict):
            raise SessionError('invalid_kubeconfig')
        if name in found:
            raise SessionError('ambiguous_context')
        found[name] = value
    return found


def _select(config: dict, context: dict, section: str, item: str) -> dict:
    name = context.get(item)
    entries = _entries(config.get(section), item)
    if not isinstance(name, str) or name not in entries:
        raise SessionError('invalid_reference')
    return entries[name]


def _trust(cluster: dict, target: ClusterTarget) -> str:
    if (cluster.keys() - {'server', 'certificate-authority-data', 'insecure-skip-tls-verify', 'extensions'}
            or cluster.get('insecure-skip-tls-verify', False) is not False):
        raise SessionError('unsupported_kubeconfig')
    if https_origin(cluster.get('server')) != target.origin:
        raise SessionError('cluster_mismatch')
    raw = _data(cluster.get('certificate-authority-data'), 'invalid_tls_configuration')
    try:
        return raw.decode('ascii')
    except UnicodeError:
        pass
    raise SessionError('invalid_tls_configuration')


def _credentials(ca: str, user: dict) -> Credentials:
    if user.keys() - {'token', 'client-certificate-data', 'client-key-data', 'extensions'}:
        raise SessionError('unsupported_authentication')
    pair = ('client-certificate-data', 'client-key-data')
    if 'token' in user and not user.keys() & set(pair):
        return Credentials(ca, token=user['token'])
    if 'token' in user or not all(key in user for key in pair):
        raise SessionError('invalid_credentials')
    cert, key = (_data(user[field], 'invalid_credentials') for field in pair)
    return Credentials(ca, client_cert=cert, client_key=key)


def _data(value: object, code: str) -> bytes:
    if isinstance(value, str) and value:
        try:
            return base64.b64decode(value, validate=True)
        except ValueError:
            pass
    raise SessionError(code)
