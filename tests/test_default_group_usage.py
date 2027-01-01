"""Nobody can say that a default security group is not used if something that can use it was not read (X-121).

Most tests scan a made-up account with three default groups: one is used, one is not, and one has no rules any more.
"""
import pytest

from tests.contract import adapter_current as scanner
from tests.contract.accounts.ec2_api import in_vpc, interface, permission, security_group
from tests.contract.aws_account import ACCOUNT, REGION, SyntheticAccount
from tests.contract.faults import FAULTS
from tests.contract.joined_services import FAR, FAR_VPC, ec2, group, join, regional
from tests.contract.network_collection import vpc
from tests.contract.test_aws_lambda import IAM

RULE = 'ec2-default-security-group-in-use'
SERVICES = ['ec2', 'vpc', 'awslambda', 'codebuild', 'emr']
VPCS = {'sg-used': 'vpc-1', 'sg-free': 'vpc-2', 'sg-closed': 'vpc-3'}
LAMBDA_USER = {'FunctionName': 'one', 'FunctionArn': f'arn:aws:lambda:{REGION}:{ACCOUNT}:function:one',
               'Role': f'arn:aws:iam::{ACCOUNT}:role/one', 'Runtime': 'python3.13',
               'VpcConfig': {'SubnetIds': ['subnet-1'], 'SecurityGroupIds': ['sg-used'], 'VpcId': 'vpc-1'}}
CLUSTER = {'Id': 'j-1', 'Name': 'one', 'Status': {'State': 'WAITING'}}
# what is not read: (operation that fails, the service that the report names, answers that make the scanner ask)
SOURCES = {
    'interfaces': ('ec2:DescribeNetworkInterfaces', 'ec2', {'lambda:ListFunctions': {'Functions': [LAMBDA_USER]}}),
    'functions': ('lambda:ListFunctions', 'awslambda', {}),
    'projects': ('codebuild:ListProjects', 'codebuild', {}),
    'one project': ('codebuild:BatchGetProjects', 'codebuild', {}),
    'clusters': ('emr:ListClusters', 'emr', {}),
    'one cluster': ('emr:DescribeCluster', 'emr', {'emr:ListClusters': {'Clusters': [CLUSTER]}})}


def default_group(name):
    """A default group with its initial rules. "sg-closed" has none any more, as AWS advises."""
    return security_group(name, [] if name == 'sg-closed' else [permission('-1', source=name)], vpc=VPCS[name], name='default',
                          outgoing=() if name == 'sg-closed' else (permission('-1', source='0.0.0.0/0'),))


def scanned(folder, services=SERVICES, ruleset='default.json', **answers):
    groups = [default_group(name) for name in VPCS] + [security_group('sg-web', [], vpc='vpc-2')]
    account = SyntheticAccount({
        'ec2:DescribeVpcs': {'Vpcs': [vpc(name) for name in VPCS.values()]},
        'ec2:DescribeSecurityGroups': in_vpc('SecurityGroups', groups),
        'ec2:DescribeNetworkInterfaces': in_vpc('NetworkInterfaces', [interface(groups[0])]),
        'codebuild:ListProjects': {'projects': ['plain']},
        'codebuild:BatchGetProjects': {'projects': [{'name': 'plain', 'arn': 'plain'}]},
        **IAM, **answers})
    ec2 = scanner.scan_aws(account, services, folder, ruleset=ruleset).results()['services']['ec2']
    vpcs = ec2['regions'][REGION]['vpcs']
    return ec2['findings'], {name: found for one in vpcs.values() for name, found in one['security_groups'].items()}


def flagged(finding):
    return [item.split('.')[6] for item in finding['items']]


def unknown(finding):
    return {seen['resource_path'].split('.')[-1]: seen['observed_attributes'].get('usage_unread_services')
            for seen in finding['evaluation_summary']['observations'] if seen['outcome'] == 'unknown'}


@pytest.mark.parametrize('fault', ['denied', 'throttled'])
@pytest.mark.parametrize('source', SOURCES)
def test_a_default_group_is_not_secure_if_a_possible_user_was_not_read(source, fault, tmp_path):
    operation, service, answers = SOURCES[source]
    findings, groups = scanned(tmp_path, **{**answers, operation: FAULTS[fault]})
    finding = findings[RULE]
    assert unknown(finding) == {'sg-free': [service]} and finding['assessment_status'] == 'incomplete'
    assert flagged(finding) == ['sg-used'], 'A group with a known user stays a finding'
    counts = finding['evaluation_summary']['counts']
    assert (counts['insecure'], counts['secure']) == (1, 2), 'The rules of sg-closed are not the initial ones'
    assert groups['sg-free']['usage_unread_services'] == [service] and 'usage_unread_services' not in groups['sg-used']


def test_a_default_group_without_a_user_is_as_before_if_everything_was_read(tmp_path):
    findings, groups = scanned(tmp_path)
    assert unknown(findings[RULE]) == {} and flagged(findings[RULE]) == ['sg-used']
    assert 'assessment_status' not in findings[RULE] and findings[RULE]['evaluation_summary']['counts']['secure'] == 3
    assert not any('usage_unread_services' in group for group in groups.values())


def test_a_service_that_was_not_selected_was_not_read_either(tmp_path):
    findings, _ = scanned(tmp_path, services=['ec2', 'awslambda'])
    assert unknown(findings[RULE]) == {'sg-free': ['emr', 'codebuild']} and flagged(findings[RULE]) == ['sg-used']


def joined_groups(functions, projects=None, **options):
    """{Region: a default group that nothing uses} after the services were joined."""
    groups = [{**group('sg-1'), 'name': 'default', 'is_default_configuration': True, 'usage_inventory_status': 'complete'}]
    services = {'ec2': ec2(groups), 'awslambda': functions, 'codebuild': projects or regional(build_projects={}),
                'emr': regional(vpcs={})}
    services['ec2']['regions'].update(ec2([dict(groups[0])], region=FAR, vpc=FAR_VPC)['regions'])
    regions = join(services, **options)['ec2']['regions']
    return {name: found['security_groups']['sg-1'] for name, region in regions.items() for found in region['vpcs'].values()}


def test_a_list_that_was_not_read_matters_only_in_its_region():
    unread = {'functions': {}, 'functions_inventory_status': 'failed'}
    found = joined_groups({'regions': {REGION: {'functions': {}}, FAR: unread}})
    assert {name: one['default_group_use'] for name, one in found.items()} == {REGION: 'none', FAR: 'unknown'}
    assert found[FAR]['usage_unread_services'] == ['awslambda'] and 'usage_unread_services' not in found[REGION]


def test_a_service_that_a_region_does_not_have_is_no_gap():
    assert {one['default_group_use'] for one in joined_groups(regional(functions={})).values()} == {'none'}


@pytest.mark.parametrize('fields, use', [
    ({'usage_unread_services': ['emr']}, 'none'), ({'usage_inventory_status': None}, 'unknown'),
    ({'is_default_configuration': False}, 'not_applicable'), ({'name': 'web'}, 'not_applicable'),
    ({'name': None, 'usage_inventory_status': None}, 'unknown')])
def test_what_a_saved_report_says_is_judged_again(fields, use):
    """An earlier answer does not stay, and a report without a status of the interfaces has no proof."""
    saved = {**group('sg-1'), 'name': 'default', 'is_default_configuration': True, 'usage_inventory_status': 'complete',
             **fields}
    services = join({'ec2': ec2([saved]), 'awslambda': regional(functions={}), 'codebuild': regional(build_projects={}),
                     'emr': regional(vpcs={})})
    assert services['ec2']['regions'][REGION]['vpcs']['vpc-1']['security_groups']['sg-1']['default_group_use'] == use
