"""What a scan does with the rules: own rulesets, exceptions, address ranges, a saved report, an update, and errors."""
import json
import sys
from unittest.mock import patch

import pytest

from ScoutSuite import __main__ as main
from tests.contract import adapter_current as scanner
from tests.contract.accounts import databases, messaging, network
from tests.contract.aws_account import SyntheticAccount


UNKNOWN_CIDRS = 'ec2-security-group-whitelists-unknown-cidrs'
PROFILES = {'policy': 'aws-compliance-policy-2026-11.json', 'benchmark': 'cis-foundations-7.1.0-partial.json'}


def _network(folder, **options):
    return scanner.scan_aws(SyntheticAccount(network.bad()), network.SERVICES, folder, **options)


def _sns(folder, **options):
    return scanner.scan_aws(SyntheticAccount(messaging.good()), ['sns'], folder, **options)


def test_profiles_have_their_fields(tmp_path):
    findings = {name: _network(tmp_path / name, ruleset=ruleset).results()['services']['ec2']['findings']
                for name, ruleset in PROFILES.items()}
    assert {finding['policy_profile']['id'] for finding in findings['policy'].values()} == {'aws-compliance-policy'}
    assert {finding['finding_disposition'] for finding in findings['policy'].values()} <= {'POLICY_VIOLATION', 'POLICY_CHECK'}
    assert any(finding.get('standard_mappings') for finding in findings['benchmark'].values())


def _rows(run):
    """What every export is made of, without the time of the scan."""
    return [{name: value for name, value in row.items() if name != 'scan_time'} for row in scanner.export_rows(run.results())]


@pytest.mark.parametrize('result_format', ['json', 'sqlite'])
def test_the_command_line_evaluates_a_saved_report_again(tmp_path, result_format):
    before = scanner.scan_aws(SyntheticAccount(databases.bad()), databases.SERVICES, tmp_path, result_format=result_format)
    rows = _rows(before)
    arguments = ['scout', 'aws', '--local', '--no-browser', '--report-dir', str(tmp_path), '--report-name', scanner.NAME]
    with patch.object(sys, 'argv', [*arguments, '--result-format', result_format]):
        assert main.run_from_cli() == 0
    assert before.results()['last_run']['run_parameters']['engine'] == 'piarun'
    assert rows and _rows(before) == rows


def test_a_report_of_the_inherited_engine_can_be_updated_and_compared(tmp_path):
    """Reports from before ticket 99 do not name their engine. A comparison warns, and no item changes because of its name."""
    saved = scanner.scan_aws(SyntheticAccount(messaging.bad()), ['sns', 'sqs'], tmp_path)
    old = saved.results()
    del old['last_run']['run_parameters']['engine']
    saved.results_file().write_text('scoutsuite_results =\n' + json.dumps(old), encoding='utf-8')
    updated = scanner.scan_aws(SyntheticAccount(messaging.bad()), ['ses'], tmp_path, update=True).results()
    again = scanner.replay(tmp_path).results()
    assert scanner.compare_reports(old, updated)['warnings'] == ['Rule engine differs: inherited -> piarun']
    assert scanner.compare_reports(updated, again)['warnings'] == []
    assert set(updated['service_list']) == {'ses', 'sns', 'sqs'}
    for service in ('sns', 'sqs'):
        assert updated['services'][service]['findings'].keys() == old['services'][service]['findings'].keys()
    changes = {row['change'] for row in scanner.compare_reports(old, updated)['items'] if row['service'] != 'ses'}
    assert changes == {'unchanged'}


def test_an_exception_with_a_key_hides_the_same_item(tmp_path):
    findings = _network(tmp_path).results()['services']['ec2']['findings']
    rule, finding = next((name, found) for name, found in findings.items() if found.get('item_keys'))
    accepted = {'ec2': {rule: [f'{finding["items"][0]} {finding["item_keys"][0]}', finding['items'][0]]}}
    (tmp_path / 'accepted.js').write_text('exceptions =\n' + json.dumps(accepted), encoding='utf-8')
    found = _network(tmp_path, exceptions=str(tmp_path / 'accepted.js')).results()['services']['ec2']['findings'][rule]
    assert found['excepted_items'] == finding['items'][:1] and 'uncertain_exceptions' not in found
    assert found['flagged_items'] == finding['flagged_items'] - 1


def test_address_ranges_of_the_user_are_known(tmp_path):
    ranges, ruleset, report = tmp_path / 'ranges.json', tmp_path / 'ruleset.json', _network(tmp_path).results_file()
    ranges.write_text(json.dumps({'prefixes': [{'ip_prefix': '203.0.113.0/24', 'name': 'office'}]}), encoding='utf-8')
    rules = {'about': 'Synthetic', 'rules': {UNKNOWN_CIDRS + '.json': [{'enabled': True, 'level': 'danger'}]}}
    ruleset.write_text(json.dumps(rules), encoding='utf-8')
    report.write_text(report.read_text(encoding='utf-8').replace(network.AWS_RANGE, '203.0.113.0/24'), encoding='utf-8')
    flagged = [scanner.replay(tmp_path, ruleset=str(ruleset), ip_ranges=given).results()['services']['ec2']['findings'][
        UNKNOWN_CIDRS]['flagged_items'] for given in ([], [str(ranges)])]
    assert flagged == [1, 0]


@pytest.mark.parametrize('broken, code', [
    ('piarun.engine.AssessmentEngine.evaluate', 106), ('ScoutSuite.bridge.run.read_collected', 106),
    ('ScoutSuite.__main__.add_filters', 107)])
def test_an_error_of_the_engine_ends_the_scan_without_a_report(tmp_path, broken, code):
    with patch(broken, side_effect=RuntimeError('synthetic')):
        run = _sns(tmp_path)
    assert run.exit_code == code and run.results_file() is None


def test_a_ruleset_that_cannot_be_read_ends_the_scan(tmp_path):
    (tmp_path / 'mine.json').write_text('{', encoding='utf-8')
    run = _sns(tmp_path, ruleset=str(tmp_path / 'mine.json'))
    assert run.exit_code == 106 and run.results_file() is None


def test_a_skipped_service_is_not_assessed_whatever_its_name_is(tmp_path):
    """The names that a reader sees, such as DocumentDB, once made a second row, and the service looked unused."""
    results = _sns(tmp_path).results()
    rows = {row['service'] for row in results['collection_status']['coverage_matrix']['rows']}
    skipped = {'apigateway', 'docdb', 'stepfunctions'}
    assert skipped <= rows and not {'api gateway', 'documentdb', 'step functions'} & rows
    assert {results['last_run']['summary'][name]['status'] for name in skipped} == {'not_assessed'}
