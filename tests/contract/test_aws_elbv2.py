"""Application, network and gateway load balancers as their collector delivers them, from answers described by hand."""
import hashlib

import pytest

from tests.contract.aws_account import ACCOUNT, NOW, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged, vpc

THROTTLED = error('Throttling')
MARKER = ('Marker', 'NextMarker')
ATTRIBUTES = [{'Key': 'deletion_protection.enabled', 'Value': 'true'}]
CERTIFICATE = f'arn:aws:acm:{REGION}:{ACCOUNT}:certificate/1'
ACL = f'arn:aws:wafv2:{REGION}:{ACCOUNT}:regional/webacl/a/id'


def identifier(name):
    return 'scoutid-' + hashlib.sha1(name.encode()).hexdigest()


def arn(kind, name):
    return f'arn:aws:elasticloadbalancing:{REGION}:{ACCOUNT}:{kind}/{name}'


def balancer(name, **change):
    return {'LoadBalancerArn': arn('loadbalancer', name), 'LoadBalancerName': name, 'DNSName': name + '.example.com',
            'Scheme': 'internal', 'Type': 'application', 'VpcId': 'vpc-1', 'State': {'Code': 'active'}, 'CreatedTime': NOW,
            'SecurityGroups': ['sg-1', 'sg-2'], **change}


def listener(name, protocol='HTTPS', port=443, **change):
    return {'ListenerArn': arn('listener', f'{name}/{port}'), 'LoadBalancerArn': arn('loadbalancer', name), 'Port': port,
            'Protocol': protocol, 'DefaultActions': [{'Type': 'fixed-response'}], **change}


def every_listener(request):
    return {'Listeners': [listener(request['LoadBalancerArn'].rpartition('/')[2])]}


def collect_balancers(*balancers, vpcs=(vpc('vpc-1'),), **answers):
    """({VPC: load balancers}, gaps, account). An answer is one of ELBv2 if it does not name another service."""
    every = {'DescribeLoadBalancers': {'LoadBalancers': list(balancers)}, 'DescribeListeners': every_listener,
             'DescribeLoadBalancerAttributes': {'Attributes': ATTRIBUTES},
             'DescribeTags': lambda request: {'TagDescriptions': [{'ResourceArn': request['ResourceArns'][0], 'Tags': [
                 {'Key': 'team', 'Value': 'y'}]}]},
             'DescribeListenerCertificates': {'Certificates': [{'CertificateArn': CERTIFICATE, 'IsDefault': True}]}, **answers}
    service, gaps, account = collect('elbv2', {name if ':' in name else 'elbv2:' + name: answer
                                               for name, answer in every.items()}, vpcs=list(vpcs))
    return {name: found.get('lbs') for name, found in service['regions'][REGION]['vpcs'].items()}, gaps, account


def names(found, place='vpc-1'):
    return [item['name'] for item in found[place].values()]


def test_an_application_load_balancer():
    found, gaps, account = collect_balancers(balancer('web'))
    assert gaps == [] and account.messages == 0 and list(found['vpc-1']) == [identifier('web')]
    assert found['vpc-1'][identifier('web')] == {
        'arn': arn('loadbalancer', 'web'), 'name': 'web', 'DNSName': 'web.example.com', 'Scheme': 'internal',
        'Type': 'application', 'VpcId': 'vpc-1', 'State': {'Code': 'active'}, 'CreatedTime': NOW, 'attributes': ATTRIBUTES,
        'security_groups': [{'GroupId': 'sg-1'}, {'GroupId': 'sg-2'}], 'tags': {'team': 'y'}, 'isNetwork': False,
        'listener_protocols': ['HTTPS'], 'listeners_count': 1, 'target_group_inventory_status': 'complete',
        'target_groups': [], 'listeners': {443: {'Protocol': 'HTTPS', 'DefaultActions': [{'Type': 'fixed-response'}],
                            'certificate_inventory_status': 'complete', 'certificate_arns': [CERTIFICATE]}}}
    assert account.requests == {'elbv2:' + name: 1 for name in (
        'DescribeLoadBalancers', 'DescribeLoadBalancerAttributes', 'DescribeTags', 'DescribeListeners',
        'DescribeListenerCertificates', 'DescribeTargetGroups')}


def test_a_network_load_balancer_without_groups_tags_and_listeners():
    raw = balancer('net', Type='network')
    del raw['SecurityGroups']
    found, gaps, account = collect_balancers(raw, DescribeListeners={'Listeners': []}, DescribeTags=denied())
    item, = found['vpc-1'].values()
    assert gaps == [] and account.messages == 1
    assert (item['isNetwork'], item['security_groups'], item['listeners'], item['listener_protocols']) == (True, [], {}, [])
    assert not {'tags', 'Tags', 'SecurityGroups', 'target_groups', 'waf_web_acl', 'LoadBalancerArn'} & {*item}


def test_listeners():
    found, gaps, account = collect_balancers(balancer('web'), DescribeListeners=paged(
        'Listeners', MARKER, [listener('web', 'HTTP', 80)], [listener('web'), listener('web', 'TLS', 8443)]))
    item, = found['vpc-1'].values()
    assert gaps == [] and item['listener_protocols'] == ['HTTP', 'HTTPS', 'TLS']
    assert {port: entry['certificate_inventory_status'] for port, entry in item['listeners'].items()} == {
        80: 'not_applicable', 443: 'complete', 8443: 'complete'}
    assert item['listeners'][80]['certificate_arns'] == [] and account.requests['elbv2:DescribeListenerCertificates'] == 2


@pytest.mark.parametrize('problem, status, reason', [
    (denied(), 'denied', 'AccessDenied'), (THROTTLED, 'failed', 'ResourceFetchFailed.listeners')])
def test_refused_listeners_keep_the_load_balancer(problem, status, reason):
    found, gaps, account = collect_balancers(balancer('web'), DescribeListeners=problem)
    item, = found['vpc-1'].values()
    assert (item['listeners'], item['listener_protocols'], item['target_group_inventory_status']) == ({}, [], 'complete')
    assert gaps == [(status, 'elbv2', reason, REGION)] and account.messages == 1


def test_load_balancers_are_sorted_by_vpc_and_asked_for_once():
    found, gaps, account = collect_balancers(
        vpcs=[vpc('vpc-1'), vpc('vpc-2')], DescribeLoadBalancers=paged(
            'LoadBalancers', MARKER, [balancer('one')], [balancer('two', VpcId='vpc-2')]))
    assert gaps == [] and (names(found), names(found, 'vpc-2')) == (['one'], ['two'])
    assert account.requests['elbv2:DescribeLoadBalancers'] == 2


def test_a_later_page_that_fails():
    pages = paged('LoadBalancers', MARKER, [balancer('one')], [balancer('two')])
    found, gaps, account = collect_balancers(DescribeLoadBalancers=broken_later(pages, 'Marker', denied()))
    assert names(found) == ['one'] and gaps == [('denied', 'elbv2', 'AccessDenied', REGION)] and account.messages == 1
    found, gaps, account = collect_balancers(DescribeLoadBalancers=broken_later(pages, 'Marker', THROTTLED))
    assert names(found) == ['one'] and account.messages == 1
    assert gaps == [('failed', 'elbv2', 'DescribeLoadBalancersThrottling', REGION)]


@pytest.mark.parametrize('operation, lost', [('DescribeLoadBalancerAttributes', 'attributes'), ('DescribeTags', 'tags')])
def test_one_refused_detail_keeps_the_load_balancer(operation, lost):
    found, gaps, account = collect_balancers(balancer('web'), **{operation: denied()})
    item, = found['vpc-1'].values()
    assert lost not in item and item['listener_protocols'] == ['HTTPS'] and account.messages == 1 and gaps == []


def test_a_load_balancer_that_is_deleted_during_the_scan_is_only_a_warning():
    _, gaps, account = collect_balancers(balancer('web'), DescribeTags=error('LoadBalancerNotFound'))
    assert gaps == [] and account.messages == 0


def test_targets():
    group = {'TargetGroupArn': arn('targetgroup', 't'), 'TargetGroupName': 't', 'TargetType': 'instance', 'Protocol': 'HTTP',
             'ProtocolVersion': 'HTTP1', 'Port': 80, 'VpcId': 'vpc-1', 'HealthCheckPath': '/up'}
    health = {'TargetHealthDescriptions': [{'Target': {'Id': 'i-1', 'Port': 80}, 'TargetHealth': {
        'State': 'unhealthy', 'Reason': 'Target.Timeout', 'Description': 'Request timed out'}}]}
    found, gaps, _ = collect_balancers(balancer('web'), DescribeTargetHealth=health, DescribeTargetGroups=paged(
        'TargetGroups', MARKER, [group], [{**group, 'TargetGroupArn': arn('targetgroup', 'u'), 'TargetGroupName': 'u'}]))
    item, = found['vpc-1'].values()
    first, second = item['target_groups']
    assert gaps == [] and (first['name'], second['name'], first['health_check']['HealthCheckPath']) == ('t', 'u', '/up')
    assert first['registered_targets'] == [{'id': 'i-1', 'port': 80, 'health_state': 'unhealthy',
                                            'health_reason': 'Target.Timeout', 'health_description': 'Request timed out'}]
    found, gaps, _ = collect_balancers(balancer('web'), DescribeTargetHealth=denied(),
                                       DescribeTargetGroups={'TargetGroups': [group]})
    item, = found['vpc-1'].values()
    assert (item['target_group_inventory_status'], item['target_groups']) == ('unknown', [])
    assert gaps == [('denied', 'elbv2', 'DescribeTargetGroupsOrHealthAccessDenied', None)]


def test_web_acls_of_balancers_that_face_the_internet():
    prefix = {'PrefixListId': 'pl-1', 'PrefixListName': 'com.amazonaws.global.cloudfront.origin-facing'}
    acl = {'Name': 'a', 'Id': 'id', 'ARN': ACL, 'DefaultAction': {'Allow': {}}, 'VisibilityConfig': {
        'SampledRequestsEnabled': True, 'CloudWatchMetricsEnabled': True, 'MetricName': 'm'}}
    balancers = [balancer('open', Scheme='internet-facing'), balancer('other', Scheme='internet-facing'), balancer('inside'),
                 balancer('net', Scheme='internet-facing', Type='network')]
    found, gaps, account = collect_balancers(*balancers, **{
        'wafv2:GetWebACLForResource': lambda request: {'WebACL': acl} if request['ResourceArn'].endswith('open') else {},
        'ec2:DescribeManagedPrefixLists': {'PrefixLists': [prefix]}})
    facts = {item['name']: [item.get(name, '-') for name in ('waf_web_acl_status', 'waf_web_acl', 'cdn_prefix_lists')]
             for item in found['vpc-1'].values()}
    lists = {'pl-1': prefix['PrefixListName']}
    assert gaps == [] and facts == {
        'open': ['associated', {'arn': ACL, 'name': 'a', 'id': 'id'}, lists], 'other': ['none', None, lists],
        'inside': ['-'] * 3, 'net': ['-'] * 3}
    assert account.requests['ec2:DescribeManagedPrefixLists'] == 1
    found, gaps, _ = collect_balancers(balancers[0], **{
        'wafv2:GetWebACLForResource': denied(), 'ec2:DescribeManagedPrefixLists': denied()})
    item, = found['vpc-1'].values()
    assert (item['waf_web_acl_status'], item['cdn_prefix_lists']) == ('unknown', None) and len(gaps) == 2


def test_a_listener_without_a_port_has_its_arn_as_its_id():
    """AWS describes the listener of a gateway load balancer without port and protocol (X-52)."""
    raw = {'ListenerArn': arn('listener', 'g'), 'LoadBalancerArn': arn('loadbalancer', 'g'), 'DefaultActions': []}
    found, gaps, _ = collect_balancers(balancer('g', Type='gateway'), DescribeListeners={'Listeners': [raw]})
    item, = found['vpc-1'].values()
    assert gaps == [] and item['listener_protocols'] == [None]
    assert item['listeners'] == {arn('listener', 'g'): {
        'DefaultActions': [], 'certificate_arns': [], 'certificate_inventory_status': 'not_applicable'}}
