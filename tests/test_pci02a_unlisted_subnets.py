"""PCI-02A: an instance in a subnet that could not be listed does not cost the whole report (D-12)."""
from tests.contract import adapter_current as scanner
from tests.contract.accounts import network
from tests.contract.aws_account import SyntheticAccount
from tests.contract.aws_errors import denied
from tests.contract.verdicts import verdict


def test_a_refused_list_of_subnets_is_a_gap(tmp_path):
    account = SyntheticAccount({**network.good(), 'ec2:DescribeSubnets': denied()})
    results = scanner.scan_aws(account, network.SERVICES, tmp_path).results()
    vpc = results['services']['ec2']['regions']['eu-west-1']['vpcs']['vpc-1']
    assert list(vpc['instances']) == ['i-own']
    assert verdict(results, 'vpc-subnet-without-flow-log').status == 'incomplete'
    assert verdict(results, 'ec2-instance-with-user-data-secrets').evidence == 'evaluated'


def test_a_listed_subnet_knows_its_instances(tmp_path):
    results = scanner.scan_aws(SyntheticAccount(network.good()), network.SERVICES, tmp_path).results()
    subnets = results['services']['vpc']['regions']['eu-west-1']['vpcs']['vpc-1']['subnets']
    assert {name: subnet.get('instances') for name, subnet in subnets.items()} == {'subnet-1': ['i-own'], 'subnet-2': None}
