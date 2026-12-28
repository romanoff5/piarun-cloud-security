"""One synthetic example for each kind of collection gap that the scanner records: the table in ticket 94 of PCI-04.

A fault is put into the answers of the provider where an answer can cause it, and into the scanner only where none can.
"""
from collections.abc import Callable
import dataclasses
import json
from types import SimpleNamespace
from unittest.mock import Mock, patch

from ScoutSuite.core.console import print_exception
from tests.contract import adapter_current as scanner
from tests.contract.accounts import databases, messaging
from tests.contract.aws_account import SyntheticAccount
from tests.contract.aws_errors import denied, error
from tests.contract.other_accounts import azure_storage_account


SNS, SQS, STORAGE, REDSHIFT = 'sns', 'sqs', 'storageaccounts', 'redshift'
CALLBACKS = 'ScoutSuite.providers.base.provider.BaseProvider._process_metadata_callbacks'  # The first step after collection.
CLEAR_TEXT = 'storageaccount-account-allowing-clear-text'


@dataclasses.dataclass(frozen=True)
class Sample:
    """scan: a folder to a run. gap: (status, scope, reason code) in the results. rule: if only this rule is concerned."""

    service: str
    scan: Callable
    gap: tuple | None
    rule: str = ''


def _raise(*_, **__):
    raise RuntimeError('synthetic')


def _aws(service, answers=None, **options):
    module = databases if service == REDSHIFT else messaging
    return lambda folder: scanner.scan_aws(SyntheticAccount({**module.good(), **(answers or {})}), [service], folder, **options)


def _azure(https_only=True):
    return lambda folder: scanner.scan_azure_storage([azure_storage_account('one', https_only)], folder)


def _broken(target, scan, replacement=_raise):
    def run(folder):
        with patch(target if target.startswith(('ScoutSuite.', 'piarun.')) else 'ScoutSuite.' + target, replacement):
            return scan(folder)
    return run


def _again(scan, second, change=lambda results: None):
    """A saved report, perhaps changed as if an older version had written it, and what a second run makes of it."""
    def run(folder):
        saved = scan(folder)
        results = saved.results()
        change(results)
        saved.results_file().write_text('scoutsuite_results =\n' + json.dumps(results), encoding='utf-8')
        return second(folder)
    return run


def _second_page_refused(request):
    if 'NextToken' in request:
        raise denied()
    return {**messaging.good()['sqs:ListQueues'], 'NextToken': 'next'}


def _not_recorded(scan):
    """A refused request whose collector neither records a gap nor logs an error. Only the counter of requests knows."""
    silent = _broken('piarun.providers.aws.gaps.report_failure', scan, lambda *_: None)
    return _broken('core.run_context.RunContext.record_collection_issue', silent, lambda *_, **__: None)


def _with_inventory(change):
    def callbacks(provider):
        for subscription in provider.services[STORAGE]['subscriptions'].values():
            change(subscription)
    return _broken(CALLBACKS, _azure(), callbacks)


def _missing_rule_file(folder):
    entry = [{'enabled': True, 'level': 'danger'}]
    rules = {'about': 'Synthetic', 'rules': {CLEAR_TEXT + '.json': entry, 'no-such-rule.json': entry}}
    (folder / 'mine.json').write_text(json.dumps(rules), encoding='utf-8')
    return scanner.scan_azure_storage([azure_storage_account('one')], folder, ruleset=str(folder / 'mine.json'))


def _google_without_projects(folder):
    """Google cannot answer the request for the projects at the moment."""
    from ScoutSuite.providers.gcp.authentication_strategy import GCPAuthenticationStrategy
    from ScoutSuite.providers.gcp.facade.base import GCPFacade
    client = Mock(**{'projects.side_effect': RuntimeError('The service is currently unavailable')})
    credentials = SimpleNamespace(default_project_id='synthetic-project', is_service_account=False)
    with patch.object(GCPAuthenticationStrategy, 'authenticate', return_value=credentials), \
            patch.object(GCPFacade, '_get_client', return_value=client), \
            patch.object(GCPFacade, '_build_arbitrary_client', return_value=Mock()), \
            patch('ScoutSuite.providers.gcp.facade.kms.kms_v1'):
        return scanner._run('gcp', folder, services=['cloudstorage'], project_id='synthetic-project')


REFUSED = _aws(SNS, {'sns:ListTopics': denied()})
REFUSED_GAP = ('denied', SNS, 'AccessDenied')
UNCLASSIFIED = ('partial', 'assessment', 'UnclassifiedError')
NOT_COLLECTED = ('partial', STORAGE, 'RulePathNotCollected')
CONTROLS = {SNS: _aws(SNS), SQS: _aws(SQS), REDSHIFT: _aws(REDSHIFT), STORAGE: _azure()}
SAMPLES = {
    'G-01 refused': Sample(SNS, REFUSED, REFUSED_GAP),
    'G-01 unsupported': Sample(SNS, _aws(SNS, {'sns:ListTopics': error('UnsupportedOperation')}),
                               ('unsupported', SNS, 'UnsupportedOperation')),
    'G-01 failed': Sample(SNS, _aws(SNS, {'sns:ListTopics': error('InternalFailure', 500)}),
                          ('failed', SNS, 'ListTopicsInternalFailure')),
    'G-02 later page': Sample(SQS, _aws(SQS, {'sqs:ListQueues': _second_page_refused}), ('partial', SQS, 'AccessDenied')),
    'G-03 detail': Sample(SQS, _aws(SQS, {'sqs:GetQueueAttributes': denied()}), ('partial', SQS, 'QueueAttributes')),
    'G-04 malformed': Sample(SQS, _aws(SQS, {'sqs:GetQueueAttributes': {}}), ('partial', SQS, 'MalformedAttributes')),
    'G-05 other list': Sample(REDSHIFT, _aws(REDSHIFT, {'ec2:DescribeVpcs': denied()}),
                              ('partial', REDSHIFT, 'DescribeVpcsIncomplete')),
    'G-06 service': Sample(SNS, _broken('piarun.providers.aws.inventory.Regions.fetch_all', _aws(SNS)),
                           ('failed', SNS, 'ServiceFetchFailed')),
    'G-07 child': Sample(SNS, _broken('piarun.providers.aws.resources.sns.topics.Topics.__init__', _aws(SNS)),
                         ('failed', SNS, 'ResourceFetchFailed.topics')),
    'G-08 task': Sample(SQS, _broken('piarun.providers.aws.facade.sqs.SQSFacade._get_queue_attributes', _aws(SQS)),
                        ('failed', 'assessment', 'ChildTaskError')),
    'G-09 whole provider': Sample(SNS, _aws(SNS, {'ec2:DescribeRegions': denied()}), ('partial', 'aws', 'RegionOptInUnverified')),
    'G-11 logged error': Sample(STORAGE, lambda folder: scanner.scan_azure_storage(_raise, folder),
                                ('partial', STORAGE, 'UnclassifiedError')),
    'G-12 taken over': Sample(SNS, _again(REFUSED, _aws('ses', update=True)), REFUSED_GAP),
    'G-13 saved': Sample(SNS, _again(REFUSED, scanner.replay), REFUSED_GAP),
    'G-14 saved without status': Sample(SNS, _again(_aws(SNS), scanner.replay, lambda results: results.pop('collection_status')),
                                        ('partial', 'assessment', 'EarlierReportWithoutStatus')),
    'G-15 no value': Sample(STORAGE, _azure(None), ('partial', STORAGE, 'RuleEvidenceUnknown'), CLEAR_TEXT),
    'G-17 error in a rule': Sample(STORAGE, _broken('piarun.rules.declared.decide', _azure()),
                                   ('partial', STORAGE, 'RuleEvidenceUnknown'), CLEAR_TEXT),
    'G-17 error in the evidence': Sample(SNS, _broken('ScoutSuite.bridge.evidence.evidence_policy_of', _aws(SNS)),
                                         ('failed', SNS, 'RuleEvaluation')),
    'G-18 counted request': Sample(SNS, _not_recorded(REFUSED), None),
    'G-19 Region without an answer': Sample(SNS, _aws(SNS, regions=['eu-west-1', 'eu-central-1']), None),
    'G-21 after collection': Sample(STORAGE, _broken(CALLBACKS, _azure(), lambda *_: print_exception('synthetic')), UNCLASSIFIED),
    'G-22 inventory is null': Sample(STORAGE, _with_inventory(lambda one: one.update(storage_accounts=None)), NOT_COLLECTED),
    'G-23 no inventory': Sample(STORAGE, _with_inventory(lambda one: one.pop('storage_accounts')), NOT_COLLECTED),
    'G-24 rule file': Sample(STORAGE, _missing_rule_file, ('failed', 'assessment', 'RuleNotEvaluated')),
    'G-25 no projects': Sample('cloudstorage', _google_without_projects, ('partial', 'cloudstorage', 'UnclassifiedError')),
}
