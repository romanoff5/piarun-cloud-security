"""PCI-02A: a collector that logs an error and returns nothing leaves a gap of its service (D-10)."""
from types import SimpleNamespace

import pytest

from ScoutSuite.core.logged_errors import record_logged_errors
from ScoutSuite.core.run_context import RunContext
from tests.contract import adapter_current as scanner


def refused(*_, **__):
    raise PermissionError('synthetic')


@pytest.mark.parametrize('scan, service', [
    (scanner.scan_azure_storage, 'storageaccounts'), (scanner.scan_gcp_storage, 'cloudstorage')])
def test_a_refused_listing_is_not_an_empty_inventory(tmp_path, monkeypatch, scan, service):
    if service == 'cloudstorage':
        monkeypatch.setattr('ScoutSuite.providers.gcp.facade.cloudstorage.run_concurrently', refused)
    results = scan(refused, tmp_path).results()
    assert results['last_run']['summary'][service]['status'] == 'incomplete'
    gap = {'status': 'partial', 'scope': service, 'reason_code': 'UnclassifiedError'}
    assert gap in results['collection_status']['issues']
    findings = results['services'][service]['findings'].values()
    assert findings and all(finding['assessment_status'] == 'incomplete' for finding in findings)


def issues_after(errors, issues=(), aliases=None):
    context = RunContext('aws')
    context.errors.extend(errors)
    for issue in issues:
        context.record_collection_issue(**issue)
    record_logged_errors(SimpleNamespace(COLLECTION_SCOPE_ALIASES=aliases or {}), context)
    return context.collection_issues


def test_an_explained_error_gets_no_second_gap():
    known = {'status': 'denied', 'scope': 'lambda', 'reason_code': 'AccessDenied', 'region': 'eu-west-1'}
    assert issues_after([{'service': 'awslambda'}], [known], {'lambda': 'awslambda'}) == [known]


def test_each_service_gets_one_gap():
    errors = [{'service': 's3'}, {'service': 's3'}, {'service': 'ec2'}, {'service': None}, {}]
    assert [issue['scope'] for issue in issues_after(errors)] == ['ec2', 's3']
