"""Keep only exact evidence leaves from an untrusted Azure response."""

from dataclasses import dataclass
import math
import re
from typing import Any
from urllib.parse import unquote, urlsplit

from piarun.providers.azure.collectors.api import CollectionOperation


ARM_IDENTITY_FIELDS = ('id', 'name', 'type', 'location')
_LEAF = ''
_MISSING = object()
_HOST = re.compile(r'(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+[A-Za-z]{2,63}')
_UNSAFE_URL = re.compile(r'[^\x21-\x7e]|[\\?#]|%(?![0-9A-Fa-f]{2})')
_SENSITIVE_TAG_KEYS = frozenset({
    'accesstoken', 'apikey', 'authorization', 'clientsecret', 'connectionstring', 'credential',
    'credentials', 'password', 'privatekey', 'refreshtoken', 'secret', 'sharedaccesssignature',
    'storageaccountkey', 'token',
})


def _scalar(value: Any) -> bool:
    return value is None or type(value) in {str, int, bool} or (type(value) is float and math.isfinite(value))


def _safe_url(raw: Any) -> bool:
    if not isinstance(raw, str) or not raw.startswith('https://') or _UNSAFE_URL.search(raw):
        return False
    try:
        parsed = urlsplit(raw)
        path = unquote(parsed.path, errors='strict')
        return bool(_HOST.fullmatch(parsed.netloc)) and not _UNSAFE_URL.search(path)
    except ValueError:
        return False


def projection_for(op: CollectionOperation) -> dict:
    tree = {} if op.graph else {key: {_LEAF: 'value'} for key in ARM_IDENTITY_FIELDS}
    for mode, paths in (('value', op.fields), ('presence', op.presence), ('url', op.urls)):
        for path in paths:
            node = tree
            parts = (path,) if path.startswith('@odata.') else path.split('.')
            for key in parts:
                node = node.setdefault(key.removesuffix('[]'), {})
            rule = 'tags' if path == 'tags' else mode
            node[_LEAF] = rule
    return tree


@dataclass(slots=True)
class Projection:
    malformed: bool = False

    def _invalid(self) -> object:
        self.malformed = True
        return _MISSING

    def _tags(self, raw: Any) -> Any:
        if not isinstance(raw, dict):
            return self._invalid()
        retained = {}
        for key, value in raw.items():
            normalized = ''.join(char for char in key.lower() if char.isalnum())
            if normalized in _SENSITIVE_TAG_KEYS:
                continue
            if type(value) is str:
                retained[key] = value
            else:
                self.malformed = True
        return retained

    def _leaf(self, raw: Any, rule: str) -> Any:
        if rule == 'tags':
            return self._tags(raw)
        if rule == 'presence':
            return bool(raw) if type(raw) is str else self._invalid()
        if rule == 'url':
            return raw if _safe_url(raw) else self._invalid()
        if _scalar(raw) or (isinstance(raw, list) and all(_scalar(item) for item in raw)):
            return raw
        return self._invalid()

    def value(self, raw: Any, tree: dict) -> Any:
        if raw is None:
            return raw
        if _LEAF in tree:
            return self._leaf(raw, tree[_LEAF])
        if isinstance(raw, list):
            return [value for item in raw if (value := self.value(item, tree)) is not _MISSING]
        if isinstance(raw, dict):
            return self.object(raw, tree)
        return self._invalid()

    def object(self, raw: dict, tree: dict) -> dict:
        projected = {}
        for key, node in tree.items():
            if key in raw:
                value = self.value(raw[key], node)
                if value is not _MISSING:
                    projected[key] = value
        return projected
