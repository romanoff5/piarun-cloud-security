"""Evidence about Network Firewall: rule groups, policies, logging and routes."""
from ScoutSuite.core.evidence.states import by_rule_file


# Six rule files share this policy, so each file is bound to its collection and field.
FILES = {
    'networkfirewall-broad-pass-rule.json': ('rule_groups', 'broad_pass'),
    'networkfirewall-stateless-default-pass.json': ('policies', 'stateless_default_pass'),
    'networkfirewall-fragment-default-pass.json': ('policies', 'stateless_fragment_default_pass'),
    'networkfirewall-logging-disabled.json': ('firewalls', 'logging_disabled'),
    'networkfirewall-no-route-references.json': ('firewalls', 'no_endpoint_routes'),
    'networkfirewall-routes-not-ready.json': ('firewalls', 'routing_not_ready'),
}


def _classify_routing(resource, field):
    state = resource.get('routing_status')
    if state not in ('endpoint_referenced', 'inactive_or_unready', 'no_endpoint_routes'):
        return 'unknown'
    bad = 'no_endpoint_routes' if field == 'no_endpoint_routes' else 'inactive_or_unready'
    return 'insecure' if state == bad else 'secure'  # Routing references only.


def _classify_default_actions(actions):
    if isinstance(actions, list) and actions and all(isinstance(x, str) for x in actions):
        return 'insecure' if 'aws:pass' in actions else 'secure'
    return 'unknown'


def _classify_firewall_review(resource, field):
    if not isinstance(resource, dict):
        return 'unknown'
    if field in ('no_endpoint_routes', 'routing_not_ready'):
        return _classify_routing(resource, field)
    if resource.get('logging_complete' if field == 'logging_disabled' else 'detail_complete') is not True:
        return 'unknown'
    if resource.get(field) is True:
        return 'insecure'
    if field == 'logging_disabled':
        destinations = resource.get('logging_destinations')
        return 'secure' if isinstance(destinations, list) and destinations else 'unknown'
    if field in ('stateless_default_pass', 'stateless_fragment_default_pass'):
        return _classify_default_actions(resource.get(field.replace('_pass', '_actions')))
    # A negative heuristic (e.g. no broad signature) is not verified protection.
    return 'unknown'


def _firewall_classifier(rule):
    return by_rule_file(rule, 'networkfirewall', FILES, _classify_firewall_review)


POLICIES = {}
# The classifier depends on the rule file or its arguments.
BOUND = {
    'networkfirewall-m10-m-v1': _firewall_classifier,
}
