"""Collected data that cannot be made from the conditions of a rule: shapes that a collector gives and a path does not show."""


FIREWALL = 'computeengine-firewall-rule-'


def _firewall(*ports):
    """As ScoutSuite/providers/gcp/resources/gce/firewalls.py writes a rule: allowed traffic has a list of ports."""
    rule = {'action': 'allowed', 'disabled': False, 'direction': 'INGRESS', 'source_ranges': ['0.0.0.0/0', '10.128.0.0/9'],
            'allowed_traffic': {'tcp': list(ports)}, 'name': 'one'}
    return {'computeengine': {'projects': {'one': {'firewalls': {'one': rule}, 'name': 'one'}}}}


def _users(*keys):
    """As ScoutSuite/providers/aliyun/resources/ram/users.py writes a user: an object with the keys."""
    return {'ram': {'users': {'one': {'name': 'one', 'api_keys': {key: {'id': key, 'status': 'Active'} for key in keys}}}}}


def _network_policy(*rules):
    """Rules for incoming traffic are a list, and what a rule leaves out is null."""
    spec = {'policy_types': ['Ingress'], 'ingress': list(rules)}
    return {'network_policy': {'v1-networking-k8s-io': {'resources': {'one': {'name': 'one', 'data': {'spec': spec}}}}}}


def _instance(group):
    instance = {'name': 'one', 'security_groups': [{'GroupId': 'sg-1', 'GroupName': group}]}
    return {'ec2': {'regions': {'one': {'name': 'one', 'vpcs': {'one': {'name': 'one', 'instances': {'one': instance}}}}}}}


def _group_that_lets_in(group):
    ports = {'0-65535': {'security_groups': [{'GroupId': group}]}}
    rules = {'ingress': {'protocols': {'TCP': {'ports': ports}}, 'count': 1}}
    return {'ec2': {'regions': {'one': {'name': 'one', 'vpcs': {'one': {'name': 'one', 'security_groups': {
        'one': {'id': 'one', 'name': 'one', 'rules': rules}}}}}}}}


ALL_PORTS = {'ports-all': _firewall('0-65535'), 'ports-one': _firewall('443')}
KEYS = {'two-keys': _users('k-1', 'k-2'), 'one-key': _users('k-1'), 'no-key': _users()}
CASES = {
    'gcp': {
        **{FIREWALL + name: ALL_PORTS for name in ('allows-all-ports', 'allows-internal-traffic', 'opens-all-ports-to-all')},
        FIREWALL + 'allows-port-range': {'ports-range': _firewall('8000-9000'), 'ports-one': _firewall('443')},
        FIREWALL + 'opens-sensitive-port-to-all': {'ports-ssh': _firewall('443', '22'), 'ports-one': _firewall('443')}},
    'aliyun': {f'ram-user-{name}': KEYS for name in ('unused-api-key', 'unused-console-password', 'with-old-api-key')},
    'kubernetes': {'networkpolicy-unrestricted-cluster-network-ingress': {
        'a-rule-for-everything': _network_policy({'ports': None, 'from': None}),
        'a-rule-with-ports': _network_policy({'ports': [{'port': 443}], 'from': None}), 'no-rule': _network_policy()}},
    'aws': {'ec2-instance-in-security-group': {
        'group-is-named': _instance('_LIST_BannedSecurityGroup'), 'group-is-not-named': _instance('web')},
        'ec2-security-group-opens-all-ports-to-self': {
            'it-lets-itself-in': _group_that_lets_in('one'), 'it-lets-another-in': _group_that_lets_in('two')}}}
