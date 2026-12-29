"""Compare shipped Kubernetes role definitions to the approved read-only matrix."""

from collections import Counter
from itertools import product
from pathlib import Path
import re

import pytest
import yaml

from piarun.providers.kubernetes.capabilities import ApiResource
from piarun.providers.kubernetes.rbac import collection_path, require_read


FEATURE = Path(__file__).resolve().parents[1] / '.scratch/pci-10a'
ROLE_SCOPES = {'piarun-kspm-namespaced-read': 'namespaced', 'piarun-kspm-cluster-read': 'cluster'}
_RESOURCE_ROW = re.compile(r'^\| P\d\d \| `([^/]+)/v1` \| `([^`]+)` \| `list` \|')
_NON_RESOURCE_ROW = re.compile(r'^\| P\d\d \| [^|]+ \| `get` \| ([^|]+) \|')


def matrix_grants():
    scope = None
    grants = Counter()
    for line in (FEATURE / 'permissions-v1.md').read_text(encoding='utf-8').splitlines():
        if line.startswith('## '):
            scope = {'## Namespaced resources': 'namespaced', '## Cluster-scoped resources': 'cluster',
                     '## Exact non-resource permissions': 'non-resource'}.get(line)
        if scope in ('namespaced', 'cluster') and (match := _RESOURCE_ROW.match(line)):
            group, resource = match.groups()
            grants[scope, '' if group == 'core' else group, resource, 'list'] += 1
        if scope == 'non-resource' and (match := _NON_RESOURCE_ROW.match(line)):
            for path in re.findall(r'`(/[^`]+)`', match[1]):
                grants[scope, '', path, 'get'] += 1
    return grants


def _role_grants(rules, scope):
    for rule in rules:
        if 'nonResourceURLs' in rule:
            assert scope == 'cluster' and set(rule) == {'nonResourceURLs', 'verbs'} and rule['verbs'] == ['get']
            for path in rule['nonResourceURLs']:
                yield 'non-resource', '', path, 'get'
        else:
            assert set(rule) == {'apiGroups', 'resources', 'verbs'} and rule['verbs'] == ['list']
            for group, resource in product(rule['apiGroups'], rule['resources']):
                yield scope, group, resource, 'list'


def manifest_grants(roles):
    scopes = set()
    grants = Counter()
    for role in roles:
        assert set(role) == {'apiVersion', 'kind', 'metadata', 'rules'}
        assert (role['apiVersion'], role['kind']) == ('rbac.authorization.k8s.io/v1', 'ClusterRole')
        assert set(role['metadata']) == {'name'}
        scope = ROLE_SCOPES[role['metadata']['name']]
        assert scope not in scopes
        scopes.add(scope)
        grants.update(_role_grants(role['rules'], scope))
    assert scopes == {'namespaced', 'cluster'}
    return grants


@pytest.fixture
def roles():
    source = (FEATURE / 'rbac/kspm-read-only.yaml').read_text(encoding='utf-8')
    return list(yaml.safe_load_all(source))


def test_manifest_matches_every_matrix_grant_and_operation(roles):
    expected = matrix_grants()
    counts = Counter(scope for scope, _, _, _ in expected)
    assert counts == {'namespaced': 13, 'cluster': 8, 'non-resource': 10}
    assert manifest_grants(roles) == expected and set(expected.values()) == {1}
    for scope, group, name, _ in expected:
        if scope == 'non-resource':
            require_read('GET', name)
        else:
            namespace = 'approved-scope' if scope == 'namespaced' else None
            path = collection_path(ApiResource(group, name), namespace)
            require_read('GET', path, 'limit=100&continue=next%3Dpage')


@pytest.mark.parametrize(('field', 'value'), [
    ('apiGroups', ['*']), ('resources', ['*']), ('resources', ['secrets']), ('resources', ['pods/log']),
    ('verbs', ['list', 'watch']), ('verbs', ['create']), ('verbs', ['*']),
])
def test_manifest_contract_rejects_broader_rules(roles, field, value):
    roles[0]['rules'][0][field] = value
    with pytest.raises(AssertionError):
        assert manifest_grants(roles) == matrix_grants()


def test_manifest_contract_rejects_wildcard_non_resource_path(roles):
    roles[1]['rules'][-1]['nonResourceURLs'].append('/apis/*')
    assert manifest_grants(roles) != matrix_grants()


def test_manifest_contract_rejects_scope_promotion(roles):
    roles[1]['rules'].append(roles[0]['rules'][0])
    assert manifest_grants(roles) != matrix_grants()
