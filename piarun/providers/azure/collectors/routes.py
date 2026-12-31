"""Bind a registry endpoint and its continuations to one exact request scope."""

from dataclasses import dataclass
from hashlib import sha256
import re
from urllib.parse import parse_qsl, urlencode, urlsplit

from piarun.providers.azure.collectors.api import CollectionOperation
from piarun.providers.azure.manifest import Destination, ReadSpec
from piarun.providers.azure.options import AzureError, identifier


_SAFE_SEGMENT = re.compile(r'[A-Za-z0-9._~()+-]+')
_UNSAFE_URL = re.compile(r'[^\x21-\x7e]|[\\#]|%(?![0-9A-Fa-f]{2})')
_UNSAFE_TOKEN = re.compile(r'[\x00-\x1f\x7f]')
_CURSOR_KEYS = frozenset({'$skiptoken', '$skipToken', '$skip'})


def arm_path(value: object) -> tuple[str, ...]:
    """Accept unambiguous original ARM path components for request interpolation."""
    if not isinstance(value, str) or not value.startswith('/'):
        raise AzureError('invalid_arm_id')
    parts = tuple(value[1:].split('/'))
    if any(not _SAFE_SEGMENT.fullmatch(part) or part in {'.', '..'} for part in parts):
        raise AzureError('invalid_arm_id')
    return parts


@dataclass(frozen=True, slots=True)
class Route:
    operation: CollectionOperation
    spec: ReadSpec
    fixed: tuple[tuple[str, str], ...]
    source_scope: str
    parent_id: str | None = None

    @classmethod
    def bind(cls, op: CollectionOperation, subscription: str, parent: str | None = None,
             *, management_scope: str | None = None) -> 'Route':
        if (op.parent is None) != (parent is None):
            raise AzureError('azure_parent_required')
        if op.graph:
            return cls._graph(op, parent)
        root = '/subscriptions/' + identifier(subscription, 'invalid_subscription_id')
        scope = management_scope or root
        template = op.path.replace('/subscriptions/{subscription}', scope, 1) if management_scope else op.path
        if parent is not None:
            arm_path(parent)
        path = template.format(subscription=subscription, parent=parent)
        if management_scope and op.key == 'rbac.management_group_membership':
            path += '/subscriptions/' + subscription
        arm_path(path)
        query = (('api-version', op.version), *op.query)
        return cls(op, op.request_spec(path), query, scope, parent)

    @classmethod
    def _graph(cls, op: CollectionOperation, parent: str | None) -> 'Route':
        if parent is not None:
            identifier(parent, 'invalid_graph_parent')
        path = '/' + op.version + op.path.format(parent_id=parent)
        arm_path(path)
        return cls(op, op.request_spec(path), op.query, '', parent)

    def initial(self) -> Destination:
        query = '?' + urlencode(self.fixed) if self.fixed else ''
        return Destination(f'https://{self.spec.host}{self.spec.path}{query}')

    def continuation(self, url: str) -> Destination:
        """Validate scope and controls, then pass the original opaque link to the transport."""
        if not self.operation.paginated or len(url) > 32768 or _UNSAFE_URL.search(url):
            raise AzureError('invalid_continuation')
        fields = self._query(url)
        token = self._cursor(fields)
        return Destination(url, sha256(token.encode('utf-8')).digest())

    def _query(self, url: str) -> dict[str, str]:
        try:
            parts = urlsplit(url)
            fields = parse_qsl(parts.query, keep_blank_values=True, strict_parsing=True,
                               max_num_fields=len(self.fixed) + 1, errors='strict')
        except ValueError:
            raise AzureError('invalid_continuation') from None
        actual = parts.path if self.operation.graph else parts.path.lower()
        expected = self.spec.path if self.operation.graph else self.spec.path.lower()
        if (not url.startswith(f'https://{self.spec.host}/') or parts.netloc != self.spec.host
                or actual != expected or len(dict(fields)) != len(fields)):
            raise AzureError('invalid_continuation')
        return dict(fields)

    def _cursor(self, fields: dict[str, str]) -> str:
        tokens = [value for key, value in fields.items() if key in _CURSOR_KEYS]
        controls = {key: value for key, value in fields.items() if key not in _CURSOR_KEYS}
        if controls != dict(self.fixed):
            raise AzureError('invalid_continuation')
        if len(tokens) != 1 or not tokens[0] or _UNSAFE_TOKEN.search(tokens[0]):
            raise AzureError('invalid_continuation')
        return tokens[0]
