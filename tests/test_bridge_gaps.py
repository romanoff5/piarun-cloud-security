"""Every kind of collection gap arrives in the findings of the new engine, also one that the bridge does not know."""
import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest

import ScoutSuite
from ScoutSuite.bridge.gaps import issues_before_rules
from ScoutSuite.core.run_context import RunContext
from ScoutSuite.providers.aws.provider import AWSProvider
from tests.contract import adapter_current as scanner
from tests.contract.accounts import databases, messaging
from tests.contract.aws_account import SyntheticAccount
from tests.engine_choice import chosen
from tests.fixtures import ROOT
from tests.gap_samples import CLEAR_TEXT, CONTROLS, SAMPLES, Sample, _broken
from tests.test_collection_gaps_arrive import lacking, recorded


def _broken_rule(folder):
    with patch('piarun.rules.declared.decide', side_effect=RuntimeError('synthetic')):
        return CONTROLS['storageaccounts'](folder)


# The samples of G-17, G-21 to G-24 name what today's engine records.
NEW = {
    'G-17 error in a rule': Sample('storageaccounts', _broken_rule,
                                   ('partial', 'storageaccounts', 'RuleEvidenceUnknown'), CLEAR_TEXT),
    'G-17 error in the evidence': Sample('sns', _broken('ScoutSuite.bridge.findings.evaluate_rule_evidence', CONTROLS['sns']),
                                         ('failed', 'sns', 'RuleEvaluation')),
}
PATH, FILE = ('partial', 'storageaccounts', 'RulePathNotCollected'), ('failed', 'assessment', 'RuleNotEvaluated')
GAPS = {'G-22 inventory is null': PATH, 'G-23 no inventory': PATH, 'G-24 rule file': FILE}


@pytest.mark.parametrize('service', CONTROLS)
def test_without_a_fault_nothing_is_missing(tmp_path, service):
    with chosen('piarun'):
        results = CONTROLS[service](tmp_path).results()
    assert recorded(results) == set() and set(lacking(results, service).values()) == {False}


@pytest.mark.parametrize('name', {**SAMPLES, **NEW})
def test_every_kind_of_gap_arrives(tmp_path, name):
    sample = {**SAMPLES, **NEW}[name]
    with chosen('piarun'):
        results = sample.scan(tmp_path).results()
    gap = GAPS.get(name, sample.gap)
    assert gap in recorded(results) if gap else recorded(results) == set()
    assert set(lacking(results, sample.service, sample.rule).values()) == {True}
    assert not results['collection_status']['complete']


def test_a_rule_that_the_scanner_could_not_read_has_an_incomplete_finding(tmp_path):
    with chosen('piarun'), patch('ScoutSuite.bridge.findings._rules_by_id', return_value={}):
        run = CONTROLS['sns'](tmp_path)
    assert run.exit_code == 200 and ('failed', 'sns', 'RuleEvaluation') in recorded(run.results())
    findings = run.results()['services']['sns']['findings']
    assert findings and {finding['assessment_status'] for finding in findings.values()} == {'incomplete'}


def test_a_region_with_a_strange_name_does_not_end_the_evaluation(tmp_path):
    """A saved report can have any name there. The item is unknown, and the gap concerns the whole service."""
    saved = scanner.scan_aws(SyntheticAccount(databases.bad()), databases.SERVICES, tmp_path)
    results = saved.results()
    regions = results['services']['rds']['regions']
    regions['eu west, 1'] = regions.pop('eu-west-1')
    for vpc in regions['eu west, 1']['vpcs'].values():
        for instance in vpc['instances'].values():
            instance.pop('StorageEncrypted', None)
    saved.results_file().write_text('scoutsuite_results =\n' + json.dumps(results), encoding='utf-8')
    with chosen('piarun'):
        run = scanner.replay(tmp_path)
    assert run.exit_code == 200 and ('partial', 'rds', 'RuleEvidenceUnknown') in recorded(run.results())


def _recorded_as(scope):
    """One gap under a name of the test, while the collection of SNS and SQS has no fault."""
    def scan(folder):
        original = ScoutSuite.__main__.record_logged_errors

        def record(provider, context):
            context.record_collection_issue('partial', scope, 'Synthetic')
            original(provider, context)
        with patch('ScoutSuite.__main__.record_logged_errors', record):
            return scanner.scan_aws(SyntheticAccount(messaging.good()), ['sns', 'sqs'], folder)
    return scan


@pytest.mark.parametrize('scope, incomplete', [
    ('sqs', {'sqs'}), ('ec2', set()), ('assessment', {'sns', 'sqs'}), ('aws', {'sns', 'sqs'}),
    ('never-heard-of', {'sns', 'sqs'})])
def test_a_gap_with_an_unknown_name_concerns_every_service(tmp_path, scope, incomplete):
    with chosen('piarun'), patch('ScoutSuite.__main__.apply_matrix'):  # Without the matrix, which has its own way.
        results = _recorded_as(scope)(tmp_path).results()
    assert {service for service in ('sns', 'sqs') if any(lacking(results, service).values())} == incomplete
    assert recorded(results) == {('partial', scope, 'Synthetic')}


def _issues(provider='aws', saved=(), recorded_now=(), errors=(), services=('sns',)):
    context = RunContext(provider=provider)
    for issue in recorded_now:
        context.record_collection_issue(*issue)
    metadata = ROOT / 'ScoutSuite/providers' / provider / 'metadata.json'
    status = {'collection_status': {'issues': [dict(zip(('status', 'scope', 'reason_code'), one)) for one in saved]}}
    aliases = AWSProvider.COLLECTION_SCOPE_ALIASES if provider == 'aws' else {}
    one = SimpleNamespace(provider_code=provider, metadata_path=metadata, service_list=list(services),
                          COLLECTION_SCOPE_ALIASES=aliases, **(status if saved else {}))
    return {(issue['scope'], issue['reason_code']) for issue in issues_before_rules(one, context, errors)}


@pytest.mark.parametrize('name, services', [
    ('ec2', {'ec2', 'vpc'}), ('lambda', {'awslambda'}), ('logs', {'cloudwatch'}), ('account', {'organizations'}),
    ('resourcegroupstaggingapi', {'backup'}), ('aws', {'assessment'}), ('Sns', {'assessment'})])
def test_names_of_the_sdk_become_services(name, services):
    assert _issues(recorded_now=[('denied', name, 'Synthetic')]) == {(service, 'Synthetic') for service in services}


def test_another_provider_has_no_names_of_aws():
    assert _issues('azure', recorded_now=[('denied', 'lambda', 'Synthetic')]) == {('assessment', 'Synthetic')}
    assert _issues('azure', recorded_now=[('denied', 'keyvault', 'Synthetic')]) == {('keyvault', 'Synthetic')}


def test_gaps_of_a_saved_report_stay_and_results_of_its_rules_do_not():
    saved = [('denied', 'sns', 'AccessDenied'), *(('partial', 'sns', reason) for reason in (
        'RuleEvidenceUnknown', 'RuleEvaluation', 'RulePathNotCollected', 'RuleNotEvaluated'))]
    assert _issues(saved=saved) == {('sns', 'AccessDenied')}


@pytest.mark.parametrize('errors, found', [
    ([{'service': 'sqs'}], {('sns', 'AccessDenied'), ('sqs', 'UnclassifiedError')}),
    ([{'service': 'sns'}], {('sns', 'AccessDenied')}),
    ([{'service': None}], {('sns', 'AccessDenied'), ('assessment', 'UnclassifiedError')})])
def test_a_logged_error_is_a_gap_unless_another_one_explains_it(errors, found):
    assert _issues(recorded_now=[('denied', 'sns', 'AccessDenied')], errors=errors) == found


def test_a_status_that_nobody_knows_is_a_gap(tmp_path):
    saved = CONTROLS['sns'](tmp_path)
    results = saved.results()
    results['collection_status']['issues'] = [{'status': 'odd', 'scope': 'sns', 'reason_code': 'Synthetic'}]
    saved.results_file().write_text('scoutsuite_results =\n' + json.dumps(results), encoding='utf-8')
    with chosen('piarun'), patch('ScoutSuite.__main__.apply_matrix'):
        assert set(lacking(scanner.replay(tmp_path).results(), 'sns').values()) == {True}
