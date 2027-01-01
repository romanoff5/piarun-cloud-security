"""The errors file describes the results beside it, and not those of an earlier scan (X-120)."""
import json

import pytest

from tests.contract import adapter_current as scanner
from tests.contract.aws_account import SyntheticAccount
from tests.contract.aws_errors import denied

ERRORS = 'scoutsuite-results/scoutsuite_errors_synthetic.json'
SNS, SQS = {'sns:ListTopics': denied()}, {'sqs:ListQueues': denied()}


def scan(folder, services, answers=None, **options):
    return scanner.scan_aws(SyntheticAccount(answers or {}), services, folder, **options)


def services_with_errors(folder):
    """None without a file."""
    path = folder / ERRORS
    return [error['service'] for error in json.loads(path.read_text(encoding='utf-8'))] if path.exists() else None


@pytest.fixture
def two_errors(tmp_path):
    scan(tmp_path, ['sns', 'sqs'], {**SNS, **SQS})
    assert sorted(services_with_errors(tmp_path)) == ['sns', 'sqs']
    return tmp_path


def test_a_new_scan_without_errors_empties_the_file_of_the_earlier_one(two_errors):
    scan(two_errors, ['sns', 'sqs'])
    assert (two_errors / ERRORS).read_text(encoding='utf-8') == '[]\n'


def test_a_new_scan_with_errors_has_only_its_own(two_errors):
    scan(two_errors, ['sns', 'sqs'], SQS)
    assert services_with_errors(two_errors) == ['sqs']


def test_a_first_scan_without_errors_has_no_file(tmp_path):
    scan(tmp_path, ['sns'])
    scan(tmp_path, ['sns'])
    assert services_with_errors(tmp_path) is None


def test_an_update_keeps_the_errors_of_services_that_it_did_not_read(two_errors):
    before = (two_errors / ERRORS).read_bytes()
    scan(two_errors, ['ses'], update=True)
    assert (two_errors / ERRORS).read_bytes() == before, 'The report still has both services with their gaps'
    scan(two_errors, ['sns'], update=True)
    assert services_with_errors(two_errors) == ['sqs'], 'sns was read now'
    scan(two_errors, ['sns'], SNS, update=True)
    assert services_with_errors(two_errors) == ['sqs', 'sns'], 'An error of now does not hide the one of before'
    scan(two_errors, ['sns', 'sqs'], update=True)
    assert services_with_errors(two_errors) == []


def test_a_saved_report_keeps_its_errors_when_it_is_evaluated_again(two_errors):
    before = (two_errors / ERRORS).read_bytes()
    scanner.replay(two_errors)
    scanner.replay(two_errors)
    assert (two_errors / ERRORS).read_bytes() == before


@pytest.mark.parametrize('content', [b'not JSON', b'{"a": 1}', b'[1]', b'["\xff"]'])
def test_a_file_that_nobody_can_read_stays_as_it_is(two_errors, content):
    (two_errors / ERRORS).write_bytes(content)
    scan(two_errors, ['ses'], update=True)
    assert (two_errors / ERRORS).read_bytes() == content
    scan(two_errors, ['ses'], {'ses:ListIdentities': denied()}, update=True)
    assert services_with_errors(two_errors) == ['ses'], 'New errors are not lost because of it'
