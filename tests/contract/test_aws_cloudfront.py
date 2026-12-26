"""CloudFront as its collector delivers it, from answers that a test describes by hand."""
import pytest

from tests.contract.accounts.edge import _distribution, MODERN
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect


def distributions(*names):
    def answer(request):
        number = int(request.get('Marker') or 0)
        more = {'NextMarker': str(number + 1)} if number + 1 < len(names) else {}
        items = [_distribution(names[number], 'https-only', MODERN)]
        return {'DistributionList': {'Marker': '', 'MaxItems': 100, 'IsTruncated': bool(more), 'Quantity': 1, 'Items': items,
                                     **more}}
    return answer


def test_a_distribution():
    service, gaps, _ = collect('cloudfront', {'cloudfront:ListDistributions': distributions('E1')})
    raw = _distribution('E1', 'https-only', MODERN)
    assert gaps == [] and service['distributions_count'] == 1 and service.service == 'cloudfront'
    assert service['distributions'] == {'E1': {
        'id': 'E1', 'name': 'E1', 'arn': raw['ARN'], 'aliases': raw['Aliases'], 'status': 'Deployed',
        'cache_behaviors': raw['CacheBehaviors'], 'restrictions': raw['Restrictions'], 'origins': raw['Origins'],
        'origin_protocol_policies': ['https-only'], 'domain_name': 'e1.cloudfront.net', 'web_acl_id': '',
        'price_class': 'PriceClass_All', 'enabled': True, 'default_cache_behavior': raw['DefaultCacheBehavior'],
        'is_ipv6_enabled': True, 'comment': '', 'http_version': 'http2', 'viewer_certificate': MODERN,
        'custom_error_responses': raw['CustomErrorResponses'], 'last_modified_time': raw['LastModifiedTime'],
        'origin_groups': None}}


@pytest.mark.parametrize('problem, status, reason', [(denied(), 'partial', 'AccessDenied'),
                                                     (error('Throttling'), 'partial', 'Throttled')])
def test_pages_of_distributions(problem, status, reason):
    service, gaps, _ = collect('cloudfront', {'cloudfront:ListDistributions': distributions('E1', 'E2')})
    assert gaps == [] and list(service['distributions']) == ['E1', 'E2']
    service, gaps, account = collect('cloudfront', {
        'cloudfront:ListDistributions': broken_later(distributions('E1', 'E2'), 'Marker', problem)})
    assert list(service['distributions']) == ['E1'] and account.messages == 1
    assert gaps == [(status, 'cloudfront', reason, None)]
