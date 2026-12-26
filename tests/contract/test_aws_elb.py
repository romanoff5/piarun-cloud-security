"""Classic Load Balancers as their collector delivers them, from answers that a test describes by hand."""
import hashlib
import json

import pytest

from tests.contract.aws_account import ACCOUNT, NOW, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged, vpc

THROTTLED = error('Throttling')
LISTENER = {'Protocol': 'HTTPS', 'LoadBalancerPort': 443, 'InstanceProtocol': 'HTTP', 'InstancePort': 80}
ATTRIBUTES = {'AccessLog': {'Enabled': False}}


def identifier(name):
    return 'scoutid-' + hashlib.sha1(name.encode()).hexdigest()


def balancer(name, *policies, **change):
    return {'LoadBalancerName': name, 'DNSName': name + '.example.com', 'CreatedTime': NOW, 'AvailabilityZones': ['a'],
            'Subnets': ['subnet-1'], 'Scheme': 'internal', 'VPCId': 'vpc-1', 'SecurityGroups': ['sg-1', 'sg-2'],
            'Instances': [{'InstanceId': 'i-1'}, {'InstanceId': 'i-2'}],
            'ListenerDescriptions': [{'Listener': LISTENER, 'PolicyNames': list(policies)}], **change}


def policy(name, kind='SSLNegotiationPolicyType', **attributes):
    return {'PolicyName': name, 'PolicyTypeName': kind, 'PolicyAttributeDescriptions': [
        {'AttributeName': key.replace('_', '-'), 'AttributeValue': value} for key, value in attributes.items()]}


def tags(*pairs):
    return lambda request: {'TagDescriptions': [{'LoadBalancerName': request['LoadBalancerNames'][0], 'Tags': [
        {'Key': key, 'Value': value} for key, value in pairs]}]}


def collect_balancers(*balancers, vpcs=(vpc('vpc-1'),), **answers):
    """({VPC: load balancers}, the Region, gaps, account)"""
    every = {'DescribeLoadBalancers': {'LoadBalancerDescriptions': list(balancers)},
             'DescribeLoadBalancerAttributes': {'LoadBalancerAttributes': ATTRIBUTES},
             'DescribeTags': tags(('a', 'b')), **answers}
    service, gaps, account = collect('elb', {'elb:' + name: answer for name, answer in every.items()}, vpcs=list(vpcs))
    region = service['regions'][REGION]
    return {name: found.get('elbs') for name, found in region['vpcs'].items()}, region, gaps, account


def test_a_load_balancer():
    found, region, gaps, account = collect_balancers(balancer('web'), DescribeTags=tags(('Name', 'x'), ('team', 'y')))
    assert gaps == [] and account.messages == 0
    assert found == {'vpc-1': {identifier('web'): {
        'name': 'web', 'DNSName': 'web.example.com', 'CreatedTime': NOW, 'AvailabilityZones': ['a'], 'Subnets': ['subnet-1'],
        'Scheme': 'internal', 'attributes': ATTRIBUTES, 'security_groups': [{'GroupId': 'sg-1'}, {'GroupId': 'sg-2'}],
        'arn': f'arn:aws:elb:{REGION}:{ACCOUNT}:load-balancer/web', 'listeners': {443: LISTENER}, 'instances': ['i-1', 'i-2'],
        'tags': {'Name': 'x', 'team': 'y'}}}}
    assert region['elb_policies'] == {}
    assert account.requests == {'elb:' + name: 1 for name in (
        'DescribeLoadBalancers', 'DescribeLoadBalancerAttributes', 'DescribeTags')}  # No policy is used, so none is asked for.


def test_the_vpc_that_a_load_balancer_is_in():
    vpcs = [vpc('vpc-1', IsDefault=True, Tags=[{'Key': 'a', 'Value': 'b'}, {'Key': 'Name', 'Value': 'first'},
                                               {'Key': 'Name', 'Value': 'second'}]), vpc('vpc-2')]
    found, region, gaps, account = collect_balancers(balancer('one'), balancer('two', VPCId='vpc-2'), vpcs=vpcs)
    assert gaps == [] and {name: [item['name'] for item in items.values()] for name, items in found.items()} == {
        'vpc-1': ['one'], 'vpc-2': ['two']}
    assert account.requests['elb:DescribeLoadBalancers'] == 1  # Once for the Region, however many VPCs it has.
    first = {name: value for name, value in region['vpcs']['vpc-1'].items() if not name.startswith('elbs')}
    assert first == {'id': 'vpc-1', 'cidr_block': '10.0.0.0/16', 'default': True, 'state': 'available', 'owner_id': ACCOUNT,
                     'arn': f'arn:aws:vpc:{REGION}:{ACCOUNT}:virtual-private-cloud/vpc-1', 'name': 'first'}
    assert region['vpcs']['vpc-2']['name'] == 'vpc-2'


def test_every_page_is_read_and_a_refused_one_keeps_those_before():
    pages = paged('LoadBalancerDescriptions', ('Marker', 'NextMarker'), [balancer('one')], [balancer('two')])
    found, _, gaps, _ = collect_balancers(DescribeLoadBalancers=pages)
    assert gaps == [] and [item['name'] for item in found['vpc-1'].values()] == ['one', 'two']
    found, _, gaps, account = collect_balancers(DescribeLoadBalancers=broken_later(pages, 'Marker', denied()))
    assert [item['name'] for item in found['vpc-1'].values()] == ['one'] and account.messages == 1
    assert gaps == [('denied', 'elb', 'AccessDenied', REGION)]
    found, _, gaps, account = collect_balancers(DescribeLoadBalancers=broken_later(pages, 'Marker', THROTTLED))
    assert found == {'vpc-1': {}} and account.messages == 2  # The load balancers of the VPC, and the policies.
    assert set(gaps) == {('failed', 'elb', 'DescribeLoadBalancersThrottling', REGION)}


@pytest.mark.parametrize('operation, lost', [('DescribeLoadBalancerAttributes', 'attributes'), ('DescribeTags', 'tags')])
def test_one_refused_detail_keeps_the_load_balancer(operation, lost):
    found, _, _, account = collect_balancers(balancer('web'), **{operation: denied()})
    item, = found['vpc-1'].values()
    assert item.get(lost) is None and item['name'] == 'web' and account.messages == 1


def shown(region):
    return {key: (found['name'], found['load_balancers'], found['reference_security_policy'])
            for key, found in region['elb_policies'].items()}


def test_policies_belong_to_the_load_balancers_that_use_them():
    """A name means something for one load balancer only. Equal policies are one entry, others get an ID of their own."""
    modern = policy('tls', Reference_Security_Policy='ELBSecurityPolicy-TLS-1-2-2017-01')
    old = policy('tls', Reference_Security_Policy='ELBSecurityPolicy-2016-08')
    answers = {'one': [modern, policy('sticky', kind='LBCookieStickinessPolicyType')], 'two': [modern], 'three': [old],
               'four': [policy('only', Reference_Security_Policy='unheard-of')]}
    asked = {}

    def policies(request):
        asked[request['LoadBalancerName']] = request['PolicyNames']
        return {'PolicyDescriptions': answers[request['LoadBalancerName']]}
    _, region, gaps, _ = collect_balancers(
        balancer('one', 'tls', 'sticky'), balancer('two', 'tls'), balancer('three', 'tls'), balancer('four', 'only'),
        DescribeLoadBalancerPolicies=policies)
    assert gaps == [] and asked == {'one': ['sticky', 'tls'], 'two': ['tls'], 'three': ['tls'], 'four': ['only']}

    def shared(name, content):
        attributes = [['Reference-Security-Policy', content]]
        return identifier(name + json.dumps(['SSLNegotiationPolicyType', attributes]))
    assert shown(region) == {
        shared('tls', 'ELBSecurityPolicy-TLS-1-2-2017-01'): ('tls', ['one', 'two'], 'modern'),
        shared('tls', 'ELBSecurityPolicy-2016-08'): ('tls', ['three'], 'legacy'),
        identifier('sticky'): ('sticky', ['one'], 'not_applicable'), identifier('only'): ('only', ['four'], 'unknown')}
    found = region['elb_policies'][identifier('only')]
    assert found['arn'] == f'arn:aws:elb:{REGION}::policy/only' and 'PolicyName' not in found
    assert found['PolicyAttributeDescriptions'] == answers['four'][0]['PolicyAttributeDescriptions']


@pytest.mark.parametrize('problem, status, code', [(denied(), 'denied', 'AccessDenied'), (THROTTLED, 'failed', 'Throttling')])
def test_refused_policies_of_one_load_balancer_keep_the_others(problem, status, code):
    def policies(request):
        if request['LoadBalancerName'] == 'one':
            raise problem
        return {'PolicyDescriptions': [policy('tls')]}
    found, region, gaps, account = collect_balancers(
        balancer('one', 'other'), balancer('two', 'tls'), DescribeLoadBalancerPolicies=policies)
    assert list(region['elb_policies']) == [identifier('tls')] and len(found['vpc-1']) == 2 and account.messages == 1
    assert gaps == [(status, 'elb', 'DescribeLoadBalancerPolicies' + code, REGION)]
