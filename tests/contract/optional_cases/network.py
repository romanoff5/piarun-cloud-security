"""EC2 and VPC. The names are those of tests/contract/accounts/optional_network.py."""
from tests.contract.accounts import optional_network as account  # noqa: F401  Used by the test.
from tests.contract.rule_cases import Case


REFUSED = ('ec2',)
EC2 = 'https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/'
ADDRESSES, TYPES = EC2 + 'using-instance-addressing.html', EC2 + 'instance-types.html'
GROUPS, ELASTIC = EC2 + 'security-group-rules.html', EC2 + 'elastic-ip-addresses-eip.html'
AWS_RANGES = 'https://docs.aws.amazon.com/vpc/latest/userguide/aws-ip-ranges.html'
DEFAULT_ACL = 'https://docs.aws.amazon.com/vpc/latest/userguide/default-network-acl.html'

CASES = [
    Case('ec2-instance-type', 'ec2-instance-type-t2micro', 'warning', {'i-small'}, TYPES),
    Case('ec2-instance-types', 'ec2-instance-type-beefy', 'warning', {'i-large'}, TYPES, missed={'i-large'}, differs='X-83'),
    Case('ec2-instance-with-public-ip', 'ec2-instance-with-public-ip', 'warning', {'i-public'}, ADDRESSES),
    Case('ec2-security-group-whitelists-non-elastic-ips', 'ec2-security-group-whitelists-non-elastic-ips', 'danger',
         {'sg-office'}, ELASTIC, missed={'sg-office'}, differs='X-84'),
    Case('ec2-security-group-whitelists-unknown-aws', 'ec2-security-group-whitelists-unknown-aws', 'danger',
         {'sg-aws'}, AWS_RANGES),
    Case('ec2-security-group-whitelists-unknown-cidrs', 'ec2-security-group-whitelists-unknown-cidrs', 'danger',
         {'sg-stranger'}, GROUPS),
    *[Case('vpc-subnet-with-default-acls', f'vpc-subnet-with-default-{side}-acls', 'warning', {'subnet-default'}, DEFAULT_ACL)
      for side in ('ingress', 'egress')]]
