"""Evidence about RDS: instances, clusters and proxies."""
import json
from functools import lru_cache
from pathlib import Path

from ScoutSuite.core.evidence.states import _p3a_status, _p4a_state


@lru_cache(maxsize=1)
def _rds_ca_catalog():
    path = (Path(__file__).resolve().parents[3] / 'piarun/providers/aws/rules/catalogs'
            / 'rds-ca-2026-11.json')
    catalog = json.loads(path.read_text(encoding='utf-8'))
    if catalog.get('schema_version') != 1 or not catalog.get('catalog_version'):
        raise ValueError('Unsupported RDS CA reference catalog')
    current = catalog.get('current_ca', [])
    deprecated = catalog.get('deprecated_ca', [])
    if (not current or not deprecated or set(current) & set(deprecated)
            or len(set(current)) != len(current)
            or len(set(deprecated)) != len(deprecated)):
        raise ValueError('Invalid RDS CA reference catalog')
    return frozenset(current), frozenset(deprecated)


def classify_rds_deletion_protection(instance):
    """Only standalone DB instances; cluster members need DBCluster evidence."""
    if not isinstance(instance, dict):
        return 'unknown'
    membership = instance.get('is_cluster_member')
    if membership is True:
        return 'not_applicable'
    if membership is not False:
        return 'unknown'
    value = instance.get('DeletionProtection')
    if value is True:
        return 'secure'
    if value is False:
        return 'insecure'
    return 'unknown'


def classify_rds_cluster_deletion_protection(cluster):
    """Aurora and Multi-AZ DB clusters, counted once per DBClusterIdentifier."""
    if not isinstance(cluster, dict):
        return 'unknown'
    value = cluster.get('DeletionProtection')
    if value is True:
        return 'secure'
    if value is False:
        return 'insecure'
    return 'unknown'


def classify_rds_ca_lifecycle(instance):
    """Current, deprecated or unknown CA; never invent validity for new names."""
    if not isinstance(instance, dict):
        return 'unknown'
    identifier = instance.get('CACertificateIdentifier')
    if not isinstance(identifier, str) or not identifier:
        return 'unknown'
    current, deprecated = _rds_ca_catalog()
    if identifier in current:
        return 'secure'
    if identifier in deprecated:
        return 'insecure'
    return 'unknown'


def classify_rds_proxy_tls(proxy):
    if not isinstance(proxy,dict):
        return 'unknown'
    return {'disabled':'insecure','enforced':'secure'}.get(
        proxy.get('tls_status'),'unknown')


def classify_p3a_rds_empty(resource):
    return _p3a_status(resource, 'target_health_status', ('no_targets',),
                       ('healthy', 'degraded', 'all_unavailable', 'transitioning'),
                       ('not_applicable',))


def classify_p3a_rds_unavailable(resource):
    return _p3a_status(resource, 'target_health_status', ('all_unavailable',),
                       ('healthy', 'degraded', 'no_targets', 'transitioning'),
                       ('not_applicable',))


def classify_p3a_rds_degraded(resource):
    return _p3a_status(resource, 'target_health_status', ('degraded',),
                       ('healthy', 'all_unavailable', 'no_targets', 'transitioning'),
                       ('not_applicable',))


def classify_p3d_rds_metric_alarm(resource):
    if not isinstance(resource, dict):
        return 'unknown'
    status = resource.get('rds_alarm_status')
    return ('insecure' if status in ('missing', 'no_action') else
            'secure' if status == 'actionable' else
            'not_applicable' if status == 'not_applicable' else 'unknown')


def classify_p3d_rds_event_subscription(resource):
    if not isinstance(resource, dict):
        return 'unknown'
    status = resource.get('rds_event_subscription_status')
    return ('insecure' if status in ('missing', 'inactive') else
            'secure' if status == 'active' else
            'not_applicable' if status == 'not_applicable' else 'unknown')


def classify_p4a_rds_enhanced_monitoring(resource):
    return _p4a_state(resource, 'enhanced_monitoring_status',
                       ('disabled',), ('enabled',), ('not_applicable',))


def classify_p4a_rds_query_metrics(resource):
    return _p4a_state(resource, 'detailed_query_metrics_status',
                       ('disabled',), ('enabled',), ('not_applicable',))


def classify_p4a_rds_iam_auth(resource):
    return _p4a_state(resource, 'iam_db_auth_status',
                       ('disabled',), ('enabled',), ('not_applicable',))


def classify_p4a_rds_baseline(resource):
    return _p4a_state(resource, 'monitoring_auth_baseline_status',
                       ('all_disabled',), ('not_all_disabled',), ('not_applicable',))


POLICIES = {
    'p4a-rds-enhanced-monitoring-v1': classify_p4a_rds_enhanced_monitoring,
    'p4a-rds-detailed-query-v1': classify_p4a_rds_query_metrics,
    'p4a-rds-iam-db-auth-v1': classify_p4a_rds_iam_auth,
    'p4a-rds-all-disabled-v1': classify_p4a_rds_baseline,
    'p3d-rds-metric-alarm-v1': classify_p3d_rds_metric_alarm,
    'p3d-rds-event-subscription-v1': classify_p3d_rds_event_subscription,
    'rds-proxy-targets-empty-v1': classify_p3a_rds_empty,
    'rds-proxy-targets-unavailable-v1': classify_p3a_rds_unavailable,
    'rds-proxy-targets-degraded-v1': classify_p3a_rds_degraded,
    'cis71-rds-deletion-protection-v1': classify_rds_deletion_protection,
    'cis71-rds-cluster-deletion-protection-v1': classify_rds_cluster_deletion_protection,
    'rds-proxy-require-tls-v1': classify_rds_proxy_tls,
    'rds-ca-lifecycle-v1': classify_rds_ca_lifecycle,
}
