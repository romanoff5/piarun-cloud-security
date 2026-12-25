"""EC2 and VPC. The names are those of tests/contract/accounts/network.py."""
from tests.contract.accounts import network as account  # noqa: F401  Used by the test.
from tests.contract.rule_cases import Case


REFUSED = ('ec2',)
VPC, EC2 = 'https://docs.aws.amazon.com/vpc/latest/userguide/', 'https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/'
EBS = 'https://docs.aws.amazon.com/ebs/latest/userguide/'
GROUPS, PORTS = VPC + 'security-group-rules.html', EC2 + 'security-group-rules-reference.html'
DEFAULT_GROUP, ACLS = VPC + 'default-security-group.html', VPC + 'nacl-rules.html'
OPEN_SUBNETS = {'subnet-newdefault', 'subnet-open', 'subnet-denyone'}


def open_port(service, names, in_range=False):
    """A port that anyone reaches. A rule for the ports 20 to 25 opens each of them."""
    missed = {'sg-openrange'} if in_range else set()
    return Case('ec2-security-group-opens-known-port-to-all', f'ec2-security-group-opens-{service}-port-to-all', 'danger',
                names | missed, PORTS, missed, differs='X-05' if in_range else '')


def plain_port(service, name):
    return Case('ec2-security-group-opens-plaintext-port', f'ec2-security-group-opens-plaintext-port-{service}', 'danger',
                {name, 'sg-openrange'}, PORTS, {'sg-openrange'}, differs='X-05')


def open_acls(kind, names, missed=()):
    return [Case(f'vpc-{kind}-network-acls-allow-all', f'vpc-{kind}-network-acls-allow-all-{direction}', 'warning',
                 names, ACLS, frozenset(missed), differs='X-07' if missed else '') for direction in ('ingress', 'egress')]


CASES = [
    Case('ec2-ami-public', 'ec2-ami-public', 'danger', {'ami-public'}, EC2 + 'sharingamis-intro.html'),
    Case('ec2-default-security-group-in-use', 'ec2-default-security-group-in-use', 'warning', {'sg-default2'}, DEFAULT_GROUP),
    Case('ec2-default-security-group-with-rules', 'ec2-default-security-group-with-rules', 'warning', {'sg-default2'},
         DEFAULT_GROUP),
    Case('ec2-ebs-snapshot-not-encrypted', 'ec2-ebs-snapshot-not-encrypted', 'danger', {'snap-plain'},
         EBS + 'ebs-encryption.html'),
    Case('ec2-ebs-snapshot-public', 'ec2-ebs-snapshot-public', 'danger', {'snap-public'},
         EBS + 'ebs-modifying-snapshot-permissions.html'),
    Case('ec2-ebs-volume-not-encrypted', 'ec2-ebs-volume-not-encrypted', 'danger', {'vol-plain'}, EBS + 'ebs-encryption.html'),
    Case('ec2-ebs-default-encryption-disabled', 'ec2-ebs-default-encryption-disabled', 'warning', {'eu-west-1'},
         EBS + 'encryption-by-default.html'),
    Case('ec2-instance-with-user-data-secrets', 'ec2-instance-with-user-data-secrets', 'danger',
         {'i-password', 'i-dbpassword'}, EC2 + 'user-data.html', {'i-dbpassword'}, differs='X-08'),
    Case('ec2-security-group-opens-all-ports-to-all', 'ec2-security-group-opens-all-ports-to-all', 'danger',
         {'sg-everything'}, GROUPS),
    Case('ec2-security-group-opens-all-ports-to-self', 'ec2-security-group-opens-all-ports-to-self', 'warning',
         {'sg-self', 'sg-default2'}, GROUPS),
    Case('ec2-security-group-opens-all-ports', 'ec2-security-group-opens-all-ports', 'warning',
         {'sg-everything', 'sg-everyport', 'sg-self', 'sg-default2'}, GROUPS),
    Case('ec2-security-group-opens-icmp-to-all', 'ec2-security-group-opens-icmp-to-all', 'warning',
         {'sg-ping', 'sg-pingv6'}, PORTS, {'sg-pingv6'}, differs='X-06'),
    open_port('SSH', {'sg-ssh', 'sg-sshv6'}, in_range=True), open_port('SMTP', {'sg-smtp'}, in_range=True),
    *[open_port(service, {name}) for service, name in (
        ('MySQL', 'sg-mysql'), ('DNS', 'sg-dns'), ('MongoDB', 'sg-mongo'), ('MsSQL', 'sg-mssql'), ('Oracle DB', 'sg-oracle'),
        ('PostgreSQL', 'sg-postgres'), ('RDP', 'sg-rdp'), ('NFS', 'sg-nfs'))],
    plain_port('FTP', 'sg-ftp'), plain_port('Telnet', 'sg-telnet'),
    Case('ec2-security-group-opens-port-range', 'ec2-security-group-opens-port-range', 'warning',
         {'sg-range', 'sg-openrange'}, GROUPS),
    Case('ec2-security-group-opens-port-to-all', 'ec2-security-group-opens-TCP-port-to-all', 'warning',
         {'sg-other', 'sg-nfs', 'sg-openrange'}, GROUPS),
    Case('ec2-security-group-opens-port-to-all', 'ec2-security-group-opens-UDP-port-to-all', 'warning',
         {'sg-dns', 'sg-snmp'}, GROUPS),
    Case('ec2-security-group-whitelists-aws', 'ec2-security-group-whitelists-aws', 'danger', {'sg-aws'},
         VPC + 'aws-ip-ranges.html'),
    Case('ec2-unused-security-group', 'ec2-unused-security-group', 'warning', {'sg-unused'}, GROUPS),
    *open_acls('custom', {'acl-open', 'acl-denyone'}, missed={'acl-denyone'}), *open_acls('default', {'acl-newdefault'}),
    Case('vpc-network-acl-not-used', 'vpc-network-acl-not-used', 'warning', {'acl-unused'}, VPC + 'vpc-network-acls.html'),
    Case('vpc-routing-tables-with-peering', 'vpc-routing-tables-with-peering', 'warning', {'pcx-whole'},
         'https://docs.aws.amazon.com/vpc/latest/peering/vpc-peering-routing.html'),
    *[Case('vpc-subnet-with-bad-acls', f'vpc-subnet-with-allow-all-{direction}-acls', 'warning', OPEN_SUBNETS, ACLS,
           {'subnet-denyone'}, differs='X-07') for direction in ('ingress', 'egress')],
    Case('vpc-subnet-without-flow-log', 'vpc-subnet-without-flow-log', 'warning', {'subnet-nolog'}, VPC + 'flow-logs.html'),
]
