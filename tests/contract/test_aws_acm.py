"""ACM certificates as their collector delivers them, from answers that a test describes by hand."""
import pytest

from piarun.providers.aws import get_non_provider_id
from tests.contract.aws_account import ACCOUNT, REGION, days_ago
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged


def arn(name):
    return f'arn:aws:acm:{REGION}:{ACCOUNT}:certificate/{name}'


def listed(name, **more):
    return {'CertificateArn': arn(name), 'DomainName': 'example.com', **more}


def described(request, days=200, **more):
    return {'Certificate': {'CertificateArn': request['CertificateArn'], 'DomainName': 'example.com', 'NotAfter': days_ago(-days),
                            'InUseBy': ['arn:user'], 'Type': 'IMPORTED', 'Status': 'ISSUED', **more}}


def collect_certificates(*names, **answers):
    """({ARN: certificate}, gaps, account)"""
    every = {'ListCertificates': {'CertificateSummaryList': [listed(name) for name in names]},
             'DescribeCertificate': described, **answers}
    service, gaps, account = collect('acm', {'acm:' + name: answer for name, answer in every.items()})
    found = service['regions'][REGION]['certificates']
    assert all(key == item['id'] == get_non_provider_id(item['arn']) for key, item in found.items())
    return {item['arn']: item for item in found.values()}, gaps, account


def verdicts(certificate):
    return certificate['expiry_status'], certificate['renewal_review_status']


def test_all_fields_and_what_follows_from_them():
    """Two certificates for one domain are two resources."""
    found, gaps, account = collect_certificates('one', 'two')
    assert list(found) == [arn('one'), arn('two')] and gaps == [] and account.messages == 0
    one = found[arn('one')]
    assert (one['name'], one['DomainName'], one['Status'], one['InUseBy']) == ('example.com', 'example.com', 'ISSUED', ['arn:user'])
    assert verdicts(one) == ('valid', 'not_due') and 198 < one['days_until_expiry'] <= 200
    assert account.requests['acm:DescribeCertificate'] == 2


@pytest.mark.parametrize('days, more, expected', [
    (30, {}, ('expiring_soon', 'review_due')), (-1, {}, ('expired', 'review_due')), (80, {}, ('valid', 'review_due')),
    (30, {'InUseBy': []}, ('expiring_soon', 'not_applicable')), (30, {'Type': 'AMAZON_ISSUED'}, ('expiring_soon', 'not_applicable'))])
def test_when_a_certificate_has_to_be_renewed(days, more, expected):
    found, _, _ = collect_certificates('one', DescribeCertificate=lambda request: described(request, days, **more))
    assert verdicts(found[arn('one')]) == expected


def test_certificates_of_every_kind_are_asked_for():
    asked = []

    def answer(request):
        asked.append(request)
        return {'CertificateSummaryList': []}
    collect_certificates(ListCertificates=answer)
    assert len(asked) == 1 and len(asked[0]['CertificateStatuses']) == 7 and len(asked[0]['Includes']['keyTypes']) == 7


def test_every_page_is_read_and_a_failed_one_keeps_those_before():
    pages = paged('CertificateSummaryList', ('NextToken', 'NextToken'), [listed('one')], [listed('two')])
    found, gaps, _ = collect_certificates(ListCertificates=pages)
    assert list(found) == [arn('one'), arn('two')] and gaps == []
    for problem, gap in ((denied(), ('denied', 'acm', 'AccessDenied', REGION)),
                         (error('Throttling'), ('failed', 'acm', 'ListCertificatesThrottling', REGION))):
        found, gaps, _ = collect_certificates(ListCertificates=broken_later(pages, 'NextToken', problem))
        assert list(found) == [arn('one')] and gaps == [gap]
    found, gaps, account = collect_certificates(ListCertificates=error('InternalFailure'))
    assert found == {} and gaps == [('failed', 'acm', 'ListCertificatesInternalFailure', REGION)] and account.messages == 1


@pytest.mark.parametrize('problem, status, code', [(denied(), 'denied', 'AccessDenied'), (error('Throttling'), 'failed', 'Throttling')])
def test_a_refused_description_costs_only_itself(problem, status, code):
    """The list knows some fields too, in another form."""
    def answer(request):
        if request['CertificateArn'] == arn('two'):
            raise problem
        return described(request)
    summary = listed('two', NotAfter=days_ago(-30), Type='IMPORTED', ExtendedKeyUsages=['TLS_WEB_SERVER_AUTHENTICATION'],
                     SubjectAlternativeNameSummaries=['example.com'], HasAdditionalSubjectAlternativeNames=False)
    found, gaps, account = collect_certificates(DescribeCertificate=answer, ListCertificates={
        'CertificateSummaryList': [listed('one'), summary, listed('three')]})
    assert list(found) == [arn('one'), arn('two'), arn('three')]
    two = found[arn('two')]
    assert two['details_collection_status'] == 'failed' and 'details_collection_status' not in found[arn('one')]
    assert two['ExtendedKeyUsages'] == [{'Name': 'TLS_WEB_SERVER_AUTHENTICATION'}]
    assert two['SubjectAlternativeNames'] == ['example.com'] and verdicts(two) == ('expiring_soon', 'unknown')
    assert gaps == [(status, 'acm', 'DescribeCertificate' + code, REGION)] and account.messages == 1
