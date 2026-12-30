"""Small inventories of AWS services as the collectors leave them, for the steps that join services."""
from tests.contract.adapter_current import ACCOUNT, joined

REGION, FAR = 'eu-west-1', 'us-east-1'
VPC, FAR_VPC = 'vpc-1', 'vpc-9'
ANYWHERE = '0.0.0.0/0'


def regional(region=REGION, **resources):
    return {'regions': {region: resources}}


def in_vpc(vpc=VPC, region=REGION, **resources):
    return regional(region, vpcs={vpc: resources})


def classic(**balancers):
    """The service of Classic Load Balancers in one VPC."""
    return regional(vpcs={VPC: {'elbs': balancers}}, elb_policies={})


def rules(ports=None, protocol='TCP'):
    """The rules of one direction. ports: {text: networks}"""
    entries = {port: {'cidrs': [{'CIDR': network} for network in networks]} for port, networks in (ports or {}).items()}
    return {'protocols': {protocol: {'ports': entries}} if entries else {}, 'count': len(entries)}


def group(name, ingress=None, egress=None):
    return {'id': name, 'name': f'name of {name}', 'rules': {'ingress': rules(ingress), 'egress': rules(egress)}}


def ec2(groups=(), instances=(), interfaces=(), region=REGION, vpc=VPC, **more):
    """EC2 with one VPC. groups, instances and interfaces: resources with an ID."""
    found = {kind: {resource['id']: resource for resource in resources} for kind, resources in (
        ('security_groups', groups), ('instances', instances), ('network_interfaces', interfaces))}
    return regional(region, **{
        'volumes': {}, 'snapshots': {}, 'instances_count': len(instances), **more,
        'vpcs': {vpc: {**found, 'instances_count': len(instances), 'instances_inventory_status': 'complete'}}})


def instance(name, subnet='subnet-1', profile=None, zone='a', interfaces=None):
    return {'id': name, 'name': f'name of {name}', 'SubnetId': subnet, 'availability_zone': zone,
            'IamInstanceProfile': profile and {'Id': profile}, 'network_interfaces': interfaces or {}}


def interface_of(*groups, public='192.0.2.1'):
    """The network interfaces of an instance: one with a public address."""
    return {'eni-0': {'Groups': [{'GroupId': name} for name in groups], 'Association': {'PublicIp': public}}}


def network(subnets=('subnet-1',), region=REGION, vpc=VPC, acls=None, **more):
    """The service VPC with one VPC."""
    return regional(region, vpcs={vpc: {'subnets': {name: {'id': name} for name in subnets}, 'network_acls': acls or {}}}, **more)


def iam(permissions=None, **roles):
    return {'roles': roles, 'permissions': permissions or {}, 'users': {}, 'groups': {}, 'policies': {}}


def role(name, *profiles):
    return {'name': name, 'arn': f'arn:aws:iam::{ACCOUNT}:role/{name}', 'id': name, 'policies': [], 'inline_policies': {},
            'instance_profiles': {profile: {'name': profile} for profile in profiles}, 'assume_role_policy': {}}


def place(services, name, *path):
    """What is at a path of a service, in the only Region and VPC unless the path starts with 'regions'."""
    node = services[name]
    for key in path if path[:1] == ('regions',) else ('regions', REGION, 'vpcs', VPC, *path):
        node = node[key]
    return node


def join(services, **options):
    """The joined services. The scan had no gap and no message."""
    provider, gaps, messages = joined(services, **options)
    assert (gaps, messages) == ([], [])
    return provider.services


def join_with_failure(services, **options):
    """The joined services of a scan that had to tell the user about a failure."""
    provider, _, messages = joined(services, **options)
    assert messages
    return provider.services


def seen(ports, protocol='TCP'):
    """An address of the attack surface with these ports. ports: {text: networks}"""
    entries = {port: {'cidrs': [{'CIDR': network} for network in networks]} for port, networks in ports.items()}
    return {'protocols': {protocol: {'ports': entries}} if entries else {}}


def surface(services, name, how=join):
    return how(services)[name].get('external_attack_surface')


def balancer(kind, scheme='internet-facing', **more):
    return {'name': 'one', 'DNSName': 'lb.invalid', 'Type': kind, 'Scheme': scheme, 'State': {'Code': 'active'},
            'security_groups': [{'GroupId': 'sg-1'}], 'listeners': {'443': {'Protocol': 'TLS', 'Certificates': []}}, **more}


def balancers(one, *open_ports, protocol='TCP'):
    known = group('sg-1')
    known['rules']['ingress'] = rules({port: [ANYWHERE] for port in open_ports}, protocol)
    return {'ec2': ec2([known]), 'elbv2': in_vpc(lbs={'one': one})}
