"""What AWS refused in EC2 and VPC is unknown: no rule passes or reports anything because of it (X-45, X-52, X-55)."""
import pytest

from tests.contract import adapter_current as scanner
from tests.contract.accounts.ec2_api import in_vpc, permission, security_group, subnet
from tests.contract.aws_account import ACCOUNT, REGION, SyntheticAccount
from tests.contract.aws_errors import denied
from tests.contract.network_collection import vpc

OPEN = security_group('sg-1', [permission('-1', source='0.0.0.0/0')])
ANSWERS = {'ec2:DescribeVpcs': {'Vpcs': [vpc('vpc-1', IsDefault=True)]},
           'ec2:DescribeSecurityGroups': in_vpc('SecurityGroups', [OPEN]),
           'ec2:DescribeSubnets': in_vpc('Subnets', [subnet('subnet-1')]),
           'ec2:GetEbsEncryptionByDefault': {'EbsEncryptionByDefault': False}}


def finding(tmp_path, service, rule, **change):
    """(flagged items, assessment of the rule) for an account in which AWS answers like this."""
    account = SyntheticAccount({**ANSWERS, **{f'ec2:{name}': answer for name, answer in change.items()}})
    results = scanner.scan_aws(account, [service], tmp_path, ruleset='detailed.json', regions=[REGION]).results()
    found = results['services'][service]['findings'][rule]
    return found['flagged_items'], found.get('assessment_status')


@pytest.mark.parametrize('service, rule, operation', [
    ('ec2', 'ec2-ebs-default-encryption-disabled', 'GetEbsEncryptionByDefault'),
    ('vpc', 'vpc-without-active-flow-log', 'DescribeVpcs')])
def test_a_rule_whose_facts_were_refused_neither_reports_nor_passes(tmp_path, service, rule, operation):
    flagged, _ = finding(tmp_path / 'whole', service, rule)
    assert flagged == 1
    assert finding(tmp_path / 'refused', service, rule, **{operation: denied()}) == (0, 'incomplete')


def test_an_open_group_is_reported_although_vpcs_are_refused(tmp_path):
    flagged, assessment = finding(tmp_path, 'ec2', 'ec2-security-group-opens-all-ports-to-all', DescribeVpcs=denied())
    assert flagged == 1 and assessment != 'pass'


def test_a_gateway_load_balancer_does_not_make_the_service_incomplete(tmp_path):
    """It has no address and no scheme, and its listener has no port."""
    arn = f'arn:aws:elasticloadbalancing:{REGION}:{ACCOUNT}:%s/gwy/g/1'
    balancer = {'LoadBalancerArn': arn % 'loadbalancer', 'LoadBalancerName': 'g', 'VpcId': 'vpc-1', 'Type': 'gateway',
                'State': {'Code': 'active'}, 'AvailabilityZones': [], 'IpAddressType': 'ipv4'}
    listener = {'ListenerArn': arn % 'listener', 'LoadBalancerArn': arn % 'loadbalancer', 'DefaultActions': []}
    account = SyntheticAccount({
        'ec2:DescribeVpcs': {'Vpcs': [vpc('vpc-1')]}, 'elbv2:DescribeLoadBalancers': {'LoadBalancers': [balancer]},
        'elbv2:DescribeListeners': {'Listeners': [listener]}, 'elbv2:DescribeTags': {'TagDescriptions': [
            {'ResourceArn': balancer['LoadBalancerArn'], 'Tags': [{'Key': 'a', 'Value': 'b'}]}]}})
    results = scanner.scan_aws(account, ['ec2', 'elbv2'], tmp_path, regions=[REGION]).results()
    found, = results['services']['elbv2']['regions'][REGION]['vpcs']['vpc-1']['lbs'].values()
    assert list(found['listeners']) == [arn % 'listener']
    reasons = {issue['reason_code'] for issue in results['collection_status']['issues'] if issue['scope'] == 'elbv2'}
    assert reasons <= {'RuleEvidenceUnknown', 'RulePathNotCollected'}  # Of rules, as for every account without an ALB.
