"""The option --engine: what it changes in a scan and its report. Ticket 94 of PCI-04."""
import asyncio
import json
import sys
from unittest.mock import patch

import pytest

from ScoutSuite import __main__ as main
from ScoutSuite.core.cli_parser import ScoutSuiteArgumentParser
from tests.contract import adapter_current as scanner
from tests.contract.accounts import databases, messaging, network
from tests.contract.aws_account import SyntheticAccount
from tests.default_output import SCANS
from tests.engine_choice import chosen, outcome


UNKNOWN_CIDRS = 'ec2-security-group-whitelists-unknown-cidrs'
PROFILES = {'policy': 'aws-compliance-policy-2026-11.json', 'benchmark': 'cis-foundations-7.1.0-partial.json'}


def _network(folder, **options):
    return scanner.scan_aws(SyntheticAccount(network.bad()), network.SERVICES, folder, **options)


@pytest.mark.parametrize('scan', [*SCANS, *PROFILES])
def test_both_engines_leave_the_same_report(tmp_path, monkeypatch, scan):
    for name, ruleset in PROFILES.items():
        monkeypatch.setitem(SCANS, name, lambda folder, ruleset=ruleset: _network(folder, ruleset=ruleset))
    folders = [tmp_path / name for name in ('inherited', 'piarun')]
    for folder in folders:
        folder.mkdir()
    code, files, before = outcome(scan, folders[0], 'inherited')
    new_code, new_files, after = outcome(scan, folders[1], None)
    assert (new_code, new_files) == (code, files)
    if before:
        assert [parts['last_run']['run_parameters'].pop('engine') for parts in (before, after)] == ['inherited', 'piarun']
        assert any(finding['checked_items'] for name in after if name.endswith('.findings') for finding in after[name].values())
    assert {name for name in {**before, **after} if before.get(name) != after.get(name)} == set()


def test_profiles_have_their_fields(tmp_path):
    with chosen('piarun'):
        findings = {name: _network(tmp_path / name, ruleset=ruleset).results()['services']['ec2']['findings']
                    for name, ruleset in PROFILES.items()}
    assert {finding['policy_profile']['id'] for finding in findings['policy'].values()} == {'aws-compliance-policy'}
    assert {finding['finding_disposition'] for finding in findings['policy'].values()} <= {'POLICY_VIOLATION', 'POLICY_CHECK'}
    assert any(finding.get('standard_mappings') for finding in findings['benchmark'].values())


def _rows(run):
    """What every export is made of, without the time of the scan."""
    return [{name: value for name, value in row.items() if name != 'scan_time'} for row in scanner.export_rows(run.results())]


def _engine(results):
    return results['last_run']['run_parameters']['engine']


def _command_line(folder, *options):
    arguments = ['scout', 'aws', '--local', '--no-browser', '--report-dir', str(folder), '--report-name', scanner.NAME]
    with patch.object(sys, 'argv', [*arguments, *options]):
        return main.run_from_cli()


@pytest.mark.parametrize('engine', [None, 'inherited', 'piarun'])
@pytest.mark.parametrize('result_format', ['json', 'sqlite'])
def test_the_command_line_evaluates_a_saved_report_with_the_chosen_engine(tmp_path, engine, result_format):
    before = scanner.scan_aws(SyntheticAccount(databases.bad()), databases.SERVICES, tmp_path, result_format=result_format)
    rows = _rows(before)
    with patch('ScoutSuite.bridge.run.evaluate', side_effect=RuntimeError) if engine == 'inherited' else chosen(None):
        options = ['--engine', engine] if engine else []
        assert _command_line(tmp_path, *options, '--result-format', result_format) == 0
    assert _engine(before.results()) == (engine or 'piarun')
    assert rows and _rows(before) == rows


def test_python_programs_can_go_back(tmp_path):
    with patch('ScoutSuite.bridge.run.evaluate', side_effect=RuntimeError):
        saved = scanner.scan_aws(SyntheticAccount(messaging.good()), ['sns'], tmp_path, engine='inherited')
    assert (saved.exit_code, _engine(saved.results())) == (0, 'inherited')
    options = {'fetch_local': True, 'report_dir': str(tmp_path), 'report_name': scanner.NAME, 'no_browser': True, 'force_write': True}
    for engine in ('piarun', 'inherited'):
        assert main.run('aws', **options, engine=engine) == 0
        assert _engine(saved.results()) == engine
    assert main.run('aws', **options) == 0
    assert _engine(saved.results()) == 'piarun'


@pytest.mark.parametrize('name', ['old', '', None])
def test_an_unknown_engine_ends_the_call_before_anything_is_read(name):
    with patch.object(main, '_run_impl', side_effect=AssertionError), pytest.raises(ValueError, match='There is no engine'):
        asyncio.run(main.run_async('aws', engine=name))


def test_every_provider_has_the_option_and_no_other_engine():
    providers = ScoutSuiteArgumentParser().subparsers.choices
    for parser in providers.values():
        option, = [action for action in parser._actions if '--engine' in action.option_strings]
        assert (option.default, option.choices) == ('piarun', ['inherited', 'piarun'])
    assert len(providers) == 7


def test_the_inherited_engine_does_not_load_the_bridge(tmp_path):
    """Only the bridge imports the new package; tools/pci_boundaries.py checks that."""
    with patch.dict(sys.modules, {name: None for name in ('ScoutSuite.bridge', 'ScoutSuite.bridge.run')}):
        assert scanner.scan_aws(SyntheticAccount(messaging.good()), ['sns'], tmp_path).exit_code == 106
        with chosen('inherited'):
            assert scanner.scan_aws(SyntheticAccount(messaging.good()), ['sns'], tmp_path).exit_code == 0


def test_a_report_and_an_update_can_have_different_engines(tmp_path):
    """The inherited engine scans two services, the default takes them over, and a user goes back. All findings of a report are
    of one engine. A comparison sees no change of an item and warns about the other engine, also for a report without a name."""
    with chosen('inherited'):
        both = scanner.scan_aws(SyntheticAccount(messaging.bad()), ['sns', 'sqs'], tmp_path).results()
    updated = scanner.scan_aws(SyntheticAccount(messaging.bad()), ['ses'], tmp_path, update=True).results()
    with chosen('inherited'):
        back = scanner.replay(tmp_path).results()
    assert [_engine(results) for results in (both, updated, back)] == ['inherited', 'piarun', 'inherited']
    assert scanner.compare_reports(both, updated)['warnings'] == ['Rule engine differs: inherited -> piarun']
    del both['last_run']['run_parameters']['engine']
    assert scanner.compare_reports(both, updated)['warnings'] == ['Rule engine differs: inherited -> piarun']
    assert scanner.compare_reports(both, back)['warnings'] == []
    assert set(updated['service_list']) == {'ses', 'sns', 'sqs'}
    for results in (updated, back):
        for service in ('sns', 'sqs'):
            assert results['services'][service]['findings'].keys() == both['services'][service]['findings'].keys()
        changes = {row['change'] for row in scanner.compare_reports(both, results)['items'] if row['service'] != 'ses'}
        assert changes == {'unchanged'}


def test_an_exception_with_a_key_hides_the_same_item(tmp_path):
    findings = _network(tmp_path).results()['services']['ec2']['findings']
    rule, finding = next((name, found) for name, found in findings.items() if found.get('item_keys'))
    accepted = {'ec2': {rule: [f'{finding["items"][0]} {finding["item_keys"][0]}', finding['items'][0]]}}
    (tmp_path / 'accepted.js').write_text('exceptions =\n' + json.dumps(accepted), encoding='utf-8')
    with chosen('piarun'):
        found = _network(tmp_path, exceptions=str(tmp_path / 'accepted.js')).results()['services']['ec2']['findings'][rule]
    assert found['excepted_items'] == finding['items'][:1] and 'uncertain_exceptions' not in found
    assert found['flagged_items'] == finding['flagged_items'] - 1


def test_address_ranges_of_the_user_are_known(tmp_path):
    ranges, ruleset, report = tmp_path / 'ranges.json', tmp_path / 'ruleset.json', _network(tmp_path).results_file()
    ranges.write_text(json.dumps({'prefixes': [{'ip_prefix': '203.0.113.0/24', 'name': 'office'}]}), encoding='utf-8')
    rules = {'about': 'Synthetic', 'rules': {UNKNOWN_CIDRS + '.json': [{'enabled': True, 'level': 'danger'}]}}
    ruleset.write_text(json.dumps(rules), encoding='utf-8')
    report.write_text(report.read_text(encoding='utf-8').replace(network.AWS_RANGE, '203.0.113.0/24'), encoding='utf-8')
    with chosen('piarun'):
        flagged = [scanner.replay(tmp_path, ruleset=str(ruleset), ip_ranges=given).results()['services']['ec2']['findings'][
            UNKNOWN_CIDRS]['flagged_items'] for given in ([], [str(ranges)])]
    assert flagged == [1, 0]


@pytest.mark.parametrize('broken', ['piarun.engine.AssessmentEngine.evaluate', 'ScoutSuite.bridge.run.read_collected'])
def test_an_error_in_the_new_engine_ends_the_scan_without_a_report(tmp_path, broken):
    with chosen('piarun'), patch(broken, side_effect=RuntimeError('synthetic')), \
            patch.object(scanner.ProcessingEngine, 'run', side_effect=AssertionError('the other engine took over')):
        run = scanner.scan_aws(SyntheticAccount(messaging.good()), ['sns'], tmp_path)
    assert run.exit_code == 106 and run.results_file() is None


def test_a_ruleset_that_cannot_be_read_ends_the_scan(tmp_path):
    (tmp_path / 'mine.json').write_text('{', encoding='utf-8')
    with chosen('piarun'):
        run = scanner.scan_aws(SyntheticAccount(messaging.good()), ['sns'], tmp_path, ruleset=str(tmp_path / 'mine.json'))
    assert run.exit_code == 106 and run.results_file() is None
