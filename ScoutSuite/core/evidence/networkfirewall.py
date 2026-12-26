"""Evidence about Network Firewall: rule groups, policies, logging and routes."""
# Six rule files share this policy, so each file is bound to its collection and field.
FILES = {
    'networkfirewall-broad-pass-rule.json': ('rule_groups', 'broad_pass'),
    'networkfirewall-stateless-default-pass.json': ('policies', 'stateless_default_pass'),
    'networkfirewall-fragment-default-pass.json': ('policies', 'stateless_fragment_default_pass'),
    'networkfirewall-logging-disabled.json': ('firewalls', 'logging_disabled'),
    'networkfirewall-no-route-references.json': ('firewalls', 'no_endpoint_routes'),
    'networkfirewall-routes-not-ready.json': ('firewalls', 'routing_not_ready'),
}
POLICIES = {}
BOUND = {}
