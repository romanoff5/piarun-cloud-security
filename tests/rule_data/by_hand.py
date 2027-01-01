"""Collected data that cannot be made from the conditions of a rule: shapes that a collector gives and a path does not show."""


FIREWALL = 'computeengine-firewall-rule-'


def firewall(*ports, **changes):
    """As ScoutSuite/providers/gcp/resources/gce/firewalls.py writes a rule: allowed traffic has a list of ports."""
    rule = {'action': 'allowed', 'disabled': False, 'direction': 'INGRESS', 'source_ranges': ['0.0.0.0/0', '10.128.0.0/9'],
            'allowed_traffic': {'tcp': list(ports)}, 'name': 'one', **changes}
    return {'computeengine': {'projects': {'one': {'firewalls': {'one': rule}, 'name': 'one'}}}}


def _users(*keys):
    """As ScoutSuite/providers/aliyun/resources/ram/users.py writes a user: an object with the keys."""
    return {'ram': {'users': {'one': {'name': 'one', 'api_keys': {key: {'id': key, 'status': 'Active'} for key in keys}}}}}


def network_policy(rules):
    """As the interface of Kubernetes answers: a list of rules for incoming traffic. What a rule does not limit is absent."""
    spec = {'policyTypes': ['Ingress'], 'podSelector': {}, 'ingress': rules}
    return {'network_policy': {'v1-networking-k8s-io': {'resources': {'one': {'name': 'one', 'data': {'spec': spec}}}}}}


def _group_that_lets_in(group):
    ports = {'0-65535': {'security_groups': [{'GroupId': group}]}}
    rules = {'ingress': {'protocols': {'TCP': {'ports': ports}}, 'count': 1}}
    return {'ec2': {'regions': {'one': {'name': 'one', 'vpcs': {'one': {'name': 'one', 'security_groups': {
        'one': {'id': 'one', 'name': 'one', 'rules': rules}}}}}}}}


def _subnet(**acl):
    """A subnet and its network ACL, as the services EC2 and VPC share them in a report."""
    vpc = {'name': 'one', 'subnets': {'subnet-1': {'id': 'subnet-1', 'network_acl': 'acl-1'}},
           'network_acls': {'acl-1': {'id': 'acl-1', **acl}}}
    return {'vpc': {'regions': {'one': {'name': 'one', 'vpcs': {'one': vpc}}}}}


def _reachable(**acl):
    """An instance with a public address in this subnet."""
    interface = {'id': 'eni-1', 'SubnetId': 'subnet-1', 'Association': {'PublicIp': '203.0.113.5'}}
    vpc = {'name': 'one', 'instances': {'i-1': {'id': 'i-1', 'network_interfaces': {'eni-1': interface}}}}
    return {'ec2': {'regions': {'one': {'name': 'one', 'vpcs': {'one': vpc}}}}, **_subnet(**acl)}


def _both_directions(value):
    return {'use_default_ingress_rules': value, 'use_default_egress_rules': value}


def _domain(name):
    return {'route53': {'regions': {'one': {'name': 'one', 'domains': {'one': {'name': name}}}}}}


def _refusal(action, resource):
    """A managed policy of the account that refuses one action."""
    statement = {'Effect': 'Deny', 'Action': action, 'Resource': f'arn:aws:iam::111122223333:{resource}'}
    policy = {'name': 'one', 'arn': 'arn:aws:iam::111122223333:policy/one', 'PolicyDocument': {'Statement': {'one': statement}}}
    return {'iam': {'policies': {'one': policy}}}


ALL_PORTS = {'ports-all': firewall('0-65535'), 'ports-one': firewall('443')}
KEYS = {'two-keys': _users('k-1', 'k-2'), 'one-key': _users('k-1'), 'no-key': _users()}
CASES = {
    'gcp': {
        **{FIREWALL + name: ALL_PORTS for name in ('allows-all-ports', 'allows-internal-traffic', 'opens-all-ports-to-all')},
        FIREWALL + 'allows-port-range': {'ports-range': firewall('8000-9000'), 'ports-one': firewall('443')},
        FIREWALL + 'opens-sensitive-port-to-all': {'ports-ssh': firewall('443', '22'), 'ports-one': firewall('443')}},
    'aliyun': {f'ram-user-{name}': KEYS for name in ('unused-api-key', 'unused-console-password', 'with-old-api-key')},
    'kubernetes': {'networkpolicy-unrestricted-cluster-network-ingress': {
        'a-rule-for-everything': network_policy([{}]), 'no-rule': network_policy([]),
        'a-rule-with-ports': network_policy([{'ports': [{'port': 443}]}])}},
    'aws': {
        'iam-lightspin-user-action-denied-for-group': {
            'a-group-and-one-action': _refusal('iam:DeleteUser', 'group/staff'),
            'a-group-and-a-pattern': _refusal('iam:Delete*', 'group/staff'),
            'a-group-and-its-own-action': _refusal('iam:DeleteGroup', 'group/staff'),
            'a-user': _refusal('iam:DeleteUser', 'user/anna'), 'no-value': _refusal(None, 'group/staff')},
        'route53-domain-transferlock-not-authorized': {
            name: _domain(name) for name in ('example.de', 'example.nz', 'example.fr', 'example.com')},
        'ec2-security-group-opens-all-ports-to-self': {
            'it-lets-itself-in': _group_that_lets_in('one'), 'it-lets-another-in': _group_that_lets_in('two')},
        'vpc-subnet-with-default-acls': {
            'default-rules': _subnet(**_both_directions(True)), 'own-rules': _subnet(**_both_directions(False)),
            'rules-not-read': _subnet()},
        'ec2-instance-with-open-nacls': {
            'open': _reachable(allow_all_ingress_traffic='100'), 'closed': _reachable(allow_all_ingress_traffic='0'),
            'not-read': _reachable()}}}
