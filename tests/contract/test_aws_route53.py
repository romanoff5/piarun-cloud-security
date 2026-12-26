"""Domains and hosted zones as their collector delivers them, from answers that a test describes by hand."""
import hashlib

import pytest

from tests.contract.aws_account import ACCOUNT, NOW
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged

DOMAINS = 'us-east-1'  # The only Region with an API for domains.


def identifier(name):
    return 'scoutid-' + hashlib.sha1(name.encode()).hexdigest()


def domain(name, **change):
    return {'DomainName': name, 'AutoRenew': True, 'TransferLock': False, 'Expiry': NOW, **change}


def zone(name):
    return {'Id': '/hostedzone/' + name, 'Name': name + '.example.', 'CallerReference': 'ref ' + name,
            'Config': {'Comment': 'c', 'PrivateZone': False}, 'ResourceRecordSetCount': 2}


def record_set(name, kind='A'):
    return {'Name': name, 'Type': kind, 'TTL': 60, 'ResourceRecords': [{'Value': '192.0.2.1'}]}


def collect_names(**answers):
    """Route 53 with one domain and one hosted zone, except for what the test says."""
    every = {'route53domains:ListDomains': {'Domains': [domain('a.example')]},
             'route53:ListHostedZones': {'HostedZones': [zone('Z1')], 'Marker': '', 'IsTruncated': False, 'MaxItems': '100'},
             'route53:ListResourceRecordSets': {'ResourceRecordSets': [record_set('a.example.')], 'IsTruncated': False,
                                                'MaxItems': '100'}}
    every.update({('route53domains:' if name == 'ListDomains' else 'route53:') + name: answer
                  for name, answer in answers.items()})
    service, gaps, account = collect('route53', every, DOMAINS)
    return service['regions'][DOMAINS], gaps, account


def test_domains_and_hosted_zones():
    found, gaps, account = collect_names()
    assert gaps == [] and account.messages == 0
    assert found['domains'] == {identifier('a.example'): {
        'id': identifier('a.example'), 'name': 'a.example', 'auto_renew': True, 'transfer_lock': False, 'expiry': NOW,
        'arn': f'arn:aws:route53:{DOMAINS}:{ACCOUNT}:domain/{identifier("a.example")}'}}
    assert found['hosted_zones'] == {'/hostedzone/Z1': {
        'id': '/hostedzone/Z1', 'name': 'Z1.example.', 'caller_reference': 'ref Z1', 'config': zone('Z1')['Config'],
        'resource_record_sets': [record_set('a.example.')], 'resource_record_set_count': 2,
        'arn': f'arn:aws:route53:{DOMAINS}::hosted-zone//hostedzone/Z1'}}


def test_fields_that_aws_left_out_are_none():
    found, gaps, _ = collect_names(
        ListDomains={'Domains': [{'DomainName': 'a.example'}]},
        ListHostedZones={'HostedZones': [{'Id': '/hostedzone/Z1', 'Name': 'n.', 'CallerReference': 'r'}], 'Marker': '',
                         'IsTruncated': False, 'MaxItems': '100'})
    domain_found, = found['domains'].values()
    zone_found, = found['hosted_zones'].values()
    assert gaps == [] and [domain_found[name] for name in ('auto_renew', 'transfer_lock', 'expiry')] == [None] * 3
    assert [zone_found[name] for name in ('config', 'resource_record_set_count')] == [None, None]


def zones(*names):
    def answer(request):
        number = int(request.get('Marker') or 0)
        more = {'NextMarker': str(number + 1)} if number + 1 < len(names) else {}
        return {'HostedZones': [zone(names[number])], 'Marker': '', 'IsTruncated': bool(more), 'MaxItems': '100', **more}
    return answer


def records(request):
    if request.get('StartRecordName'):
        return {'ResourceRecordSets': [record_set('b.')], 'IsTruncated': False, 'MaxItems': '1'}
    return {'ResourceRecordSets': [record_set('a.')], 'IsTruncated': True, 'NextRecordName': 'b.', 'NextRecordType': 'A',
            'MaxItems': '1'}


TWO_PAGES = {'ListDomains': (paged('Domains', ('Marker', 'NextPageMarker'), [domain('a.example')], [domain('b.example')]),
                             'Marker'),
             'ListHostedZones': (zones('Z1', 'Z2'), 'Marker'), 'ListResourceRecordSets': (records, 'StartRecordName')}


def in_short(found):
    """Names of domains and zones, and names of the records of the first zone."""
    zone_found = next(iter(found['hosted_zones'].values()), {})
    sets = zone_found.get('resource_record_sets')
    return {'ListDomains': [item['name'] for item in found['domains'].values()],
            'ListHostedZones': [name.rpartition('/')[2] for name in found['hosted_zones']],
            'ListResourceRecordSets': None if sets is None else [item['Name'] for item in sets]}


def test_every_page_of_route_53_is_read():
    found, gaps, _ = collect_names(**{name: answer for name, (answer, _) in TWO_PAGES.items()})
    assert gaps == []
    assert in_short(found) == {'ListDomains': ['a.example', 'b.example'], 'ListHostedZones': ['Z1', 'Z2'],
                               'ListResourceRecordSets': ['a.', 'b.']}


@pytest.mark.parametrize('operation, first, scope, region', [
    ('ListDomains', ['a.example'], 'route53domains', DOMAINS), ('ListHostedZones', ['Z1'], 'route53', None),
    ('ListResourceRecordSets', ['a.'], 'route53', None)])
def test_a_later_page_of_route_53_that_fails(operation, first, scope, region):
    """A refusal keeps the pages before it. After another failure they are lost today."""
    answer, token = TWO_PAGES[operation]
    found, gaps, account = collect_names(**{operation: broken_later(answer, token, denied())})
    assert in_short(found)[operation] == first and account.messages == 1
    assert gaps == [('denied', scope, 'AccessDenied', region)]
    found, gaps, account = collect_names(**{operation: broken_later(answer, token, error('ThrottlingException'))})
    assert in_short(found)[operation] == (None if operation == 'ListResourceRecordSets' else [])
    second = [('failed', 'route53', 'ResourceFetchFailed.hosted_zones', DOMAINS)] if operation == 'ListHostedZones' else []
    assert gaps == [('failed', 'route53', operation + 'ThrottlingException', region), *second]
    assert account.messages == len(gaps)
    others = {*TWO_PAGES} - {operation, 'ListResourceRecordSets'}
    assert all(in_short(found)[name] for name in others)
