"""Failures outside the rules: no refused, interrupted or incomplete answer looks like a good result."""
import asyncio
import functools
import importlib

import pytest

from tests.contract import adapter_current as scanner
from tests.contract.accounts import databases, iam, messaging
from tests.contract.aws_account import SyntheticAccount
from tests.contract.aws_errors import denied
from tests.contract.canonical import findings_of, status_of
from tests.contract.comparison import compare, unexplained
from tests.contract.faults import FAULTS, ReversedAccount, looks_better, with_fault
from tests.contract.verdicts import verdict


POLICY = ('item', 'elb', 'elb-older-ssl-policy', 'us-east-1', 'arn:aws:elb:us-east-1::policy/tls-shared',
          'reference_security_policy')
KNOWN = [(POLICY, 'old defect', 'X-10')]
GROUPS = ('iam', 'network', 'edge', 's3', 'databases', 'trails', 'messaging')


def scan(module, account, folder):
    return scanner.scan_aws(account, module.SERVICES, folder, **getattr(module, 'OPTIONS', {}))


def statuses(results, wanted):
    return {status_of(finding) for service, _, finding in findings_of(results) if service == wanted}


@pytest.fixture(scope='module')
def bad_scan(tmp_path_factory):
    @functools.cache
    def run(group):
        module = importlib.import_module('tests.contract.accounts.' + group)
        account = SyntheticAccount(module.bad())
        return module, account.requests, scan(module, account, tmp_path_factory.mktemp(group)).results()

    return run


@pytest.mark.parametrize('group', GROUPS)
def test_each_refused_operation_leaves_a_gap(bad_scan, tmp_path, group):
    module, requests, before = bad_scan(group)
    better = {}
    for name in sorted(name for name in requests if not name.startswith('sts:')):
        after = scan(module, with_fault(module.bad(), name, 'denied'), tmp_path).results()
        better[name] = list(looks_better(before, after))
    assert better and {name: rules for name, rules in better.items() if rules} == {}


@pytest.mark.parametrize('fault', sorted(FAULTS))
@pytest.mark.parametrize('operation, rule', [
    ('rds:DescribeDBSnapshotAttributes', 'rds-snapshot-public'),
    ('rds:DescribeDBInstances', 'rds-instance-publicly-accessible')])
def test_every_kind_of_error_is_unknown(tmp_path, fault, operation, rule):
    run = scan(databases, with_fault(databases.good(), operation, fault), tmp_path)
    assert run.exit_code == 200
    assert verdict(run.results(), rule).status == 'incomplete'


def test_a_refused_second_page_is_a_gap(tmp_path):  # The first page is lost, see X-17.
    def pages(request):
        if 'Marker' in request:
            raise denied()
        return {**iam.bad()['iam:ListUsers'], 'IsTruncated': True, 'Marker': 'next'}

    results = scan(iam, SyntheticAccount({**iam.bad(), 'iam:ListUsers': pages}), tmp_path).results()
    assert statuses(results, 'iam') <= {'incomplete', 'flagged'}
    assert verdict(results, 'iam-user-without-mfa').status == 'incomplete'


def test_an_answer_without_its_content_is_a_gap(tmp_path):
    results = scan(messaging, SyntheticAccount({**messaging.good(), 'sqs:GetQueueAttributes': {}}), tmp_path).results()
    assert statuses(results, 'sqs') == {'incomplete'}


def test_a_cancelled_scan_leaves_no_report(tmp_path):
    outcome = scanner.cancel_scan(SyntheticAccount(databases.good()), databases.SERVICES, tmp_path)
    assert isinstance(outcome, asyncio.CancelledError)
    assert not [path for path in tmp_path.rglob('*') if path.is_file()]


@pytest.mark.parametrize('group', GROUPS)
def test_the_order_of_answers_means_nothing(bad_scan, tmp_path, group):
    module, _, before = bad_scan(group)
    after = scan(module, ReversedAccount(module.bad()), tmp_path).results()
    assert unexplained(compare(before, after), KNOWN) == []
