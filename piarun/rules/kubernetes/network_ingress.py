"""Compare HTTP Ingress routes with their declared TLS hosts and references."""

from __future__ import annotations

from collections.abc import Mapping
import re

from piarun.model import Resource
from piarun.rules.kubernetes.network_evidence import declaration, name_of, spec_of, value_or
from piarun.rules.kubernetes.network_profile import IngressPolicy, NamespacedName
from piarun.rules.kubernetes.workload_evidence import ABSENT, Decision, Unobserved, document, entries, inapplicable, unknown


_DNS_LABEL = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?')


def _host(value: str) -> str:
    if type(value) is not str:
        raise Unobserved('InvalidIngressHost')
    hostname = value.removeprefix('*.')
    if len(value) > 253 or not all(_DNS_LABEL.fullmatch(label) for label in hostname.split('.')):
        raise Unobserved('InvalidIngressHost')
    return value


def _backend(value: object, namespace: str) -> Mapping:
    backend = document(value, optional=False)
    service, resource = backend.get('service', ABSENT), backend.get('resource', ABSENT)
    if (service is ABSENT) == (resource is ABSENT):
        raise Unobserved('InvalidIngressBackend')
    if service is not ABSENT:
        service = document(service, optional=False)
        port = document(service.get('port', ABSENT), optional=False)
        name, number = value_or(port, 'name', str, ''), value_or(port, 'number', int, 0)
        if not value_or(service, 'name', str, '') or bool(name) == bool(number) or not 0 <= number <= 65535:
            raise Unobserved('InvalidIngressBackend')
        return {'namespace': namespace, 'service': service['name'], 'port': name or number}
    resource = document(resource, optional=False)
    if not value_or(resource, 'kind', str, '') or not value_or(resource, 'name', str, ''):
        raise Unobserved('InvalidIngressBackend')
    return {'namespace': namespace, 'resource': resource}


def _http_paths(rule: Mapping) -> tuple[str, tuple]:
    host = value_or(rule, 'host', str, '')
    if host:
        _host(host)
    http = document(rule.get('http', ABSENT), optional=False)
    paths = entries(http, 'paths')
    if not paths:
        raise Unobserved('IngressPathsUnavailable')
    return host, paths


def _http_route(host: str, data: object, namespace: str) -> dict:
    route = document(data, optional=False)
    path, path_type = value_or(route, 'path', str, ''), value_or(route, 'pathType', str, '')
    known_type = path_type in ('Exact', 'Prefix', 'ImplementationSpecific')
    if not known_type or path_type != 'ImplementationSpecific' and not path.startswith('/'):
        raise Unobserved('InvalidIngressPath')
    return {'host': host, 'path': path, 'pathType': path_type, 'backend': _backend(route.get('backend', ABSENT), namespace)}


def _routes(spec: Mapping, namespace: str) -> tuple[list[dict], list[str]]:
    routes, unresolved = [], []
    if 'defaultBackend' in spec:
        try:
            routes.append({'host': '', 'defaultBackend': _backend(spec['defaultBackend'], namespace)})
        except Unobserved as error:
            unresolved.append(str(error))
    for data in entries(spec, 'rules'):
        try:
            host, paths = _http_paths(document(data, optional=False))
        except Unobserved as error:
            unresolved.append(str(error))
            continue
        for path in paths:
            try:
                routes.append(_http_route(host, path, namespace))
            except Unobserved as error:
                unresolved.append(str(error))
    return routes, unresolved


def _tls(spec: Mapping) -> tuple[list[dict], list[str]]:
    entries_found, unresolved = [], []
    for data in entries(spec, 'tls'):
        try:
            source = document(data, optional=False)
            hosts = tuple(_host(host) for host in entries(source, 'hosts'))
            secret = value_or(source, 'secretName', str, '')
            if secret:
                _host(secret)
                if '*' in secret:
                    raise Unobserved('InvalidIngressSecretReference')
            entries_found.append({'hosts': hosts, 'secretName': secret})
        except Unobserved:
            unresolved.append('MalformedTLSDeclaration')
    return entries_found, unresolved


def _wildcard_covers(pattern: str, host: str) -> bool:
    return pattern.startswith('*.') and host.count('.') == pattern.count('.') and host.endswith(pattern[1:])


def _covered(host: str, tls: dict, wildcard: bool | None) -> bool | None:
    if not host:
        return not tls['hosts']
    if host in tls['hosts']:
        return True
    if not host.startswith('*.') and any(_wildcard_covers(item, host) for item in tls['hosts']):
        return wildcard
    return False


def _route_status(host: str, declarations: list[dict], namespace: str, policy: IngressPolicy) -> bool | None:
    results = []
    for tls in declarations:
        secret = tls['secretName']
        if secret and (policy.secrets is None or NamespacedName(namespace, secret) in policy.secrets):
            results.append(_covered(host, tls, policy.wildcard_hosts))
    return True if True in results else None if None in results else False


def _scope(host: str, policy: IngressPolicy) -> bool | None:
    if not host:
        return None if policy.hostless is None else policy.hostless == 'named-default'
    return policy.wildcard_hosts if host.startswith('*.') else True


def _check_routes(routes: list[dict], tls: list[dict], namespace: str, policy: IngressPolicy, tls_complete: bool):
    unresolved, violations, covered = [], [], []
    for route in routes:
        apply = _scope(route['host'], policy)
        if apply is None:
            unresolved.append('IngressHostPolicyUnavailable')
        if not apply:
            continue
        covered.append(route)
        status = _route_status(route['host'], tls, namespace, policy)
        if status is None:
            unresolved.append('IngressWildcardPolicyUnavailable')
        if status is False and tls_complete:
            violations.append(route)
    return covered, violations, unresolved


def ingress_tls(resource: Resource, policy: IngressPolicy) -> Decision:
    spec, namespace = spec_of(resource), name_of(resource).namespace
    ingress_class = value_or(spec, 'ingressClassName', str, None)
    if policy.classes is None or ingress_class is None and None not in policy.classes:
        return unknown('IngressClassPolicyUnavailable', ingressClass=ingress_class)
    if ingress_class not in policy.classes:
        return inapplicable('IngressClassOutsideProfile', ingressClass=ingress_class)
    routes, route_errors = _routes(spec, namespace)
    tls, tls_errors = _tls(spec)
    covered, violations, uncertain = _check_routes(routes, tls, namespace, policy, not tls_errors)
    unresolved = (*route_errors, *tls_errors, *uncertain)
    evidence = {'ingressClass': ingress_class, 'routes': tuple(covered), 'tls': tuple(tls)}
    if not covered and not unresolved:
        return inapplicable('NoCoveredIngressRoutes', **evidence)
    return declaration(tuple(violations), unresolved, **evidence)
