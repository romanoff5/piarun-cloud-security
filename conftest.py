"""Default offline policy; installed before any test module imports ScoutSuite."""

import json
from pathlib import Path
import sys

import pytest

from tests.offline import OfflineGuard, validate_test_item
from tools.ci_shards import select


offline_guard = OfflineGuard().install()
verified_cases = {}
warning_counts = {}
shard_evidence = {}


def pytest_addoption(parser):
    parser.addoption('--offline-manifest-report', help='Write fixture validity and actual verification results as JSON')
    parser.addoption('--shard', help='Run one part of the tests, for example 2/4. tools/ci_shards.py puts the parts together')


def pytest_configure(config):
    if config.option.basetemp is None:
        config.option.basetemp = str(offline_guard.home / 'pytest-temp')


def pytest_collection_modifyitems(config, items):
    from tests.fixtures import read_manifest, validate_manifest_catalog

    try:
        validate_manifest_catalog(read_manifest())
    except ValueError as error:
        raise pytest.UsageError(str(error)) from error
    for item in items:
        try:
            validate_test_item(item)
        except ValueError as error:
            raise pytest.UsageError(item.nodeid + ': ' + str(error)) from error
    try:
        offline_guard.assert_no_violations()
    except AssertionError as error:
        raise pytest.UsageError(str(error)) from error
    if config.option.shard:
        keep_shard(config, items)


def keep_shard(config, items):
    try:
        shard_evidence['shard'] = select([item.nodeid for item in items], config.option.shard)
    except ValueError as error:
        raise pytest.UsageError(str(error)) from error
    mine = set(shard_evidence['shard']['selected'])
    config.hook.pytest_deselected(items=[item for item in items if item.nodeid not in mine])
    items[:] = [item for item in items if item.nodeid in mine]


def pytest_sessionfinish(session, exitstatus):
    try:
        offline_guard.assert_no_violations()
    except AssertionError:
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
        raise


def pytest_warning_recorded(warning_message, when, nodeid, location):
    filename = Path(warning_message.filename).as_posix()
    if 'ScoutSuite/' in filename:
        source = 'ScoutSuite/' + filename.split('ScoutSuite/', 1)[1]
    elif 'site-packages/' in filename:
        source = filename.split('site-packages/', 1)[1]
    else:
        source = Path(filename).name
    key = source + ':' + warning_message.category.__name__
    warning_counts[key] = warning_counts.get(key, 0) + 1


@pytest.fixture
def offline():
    return offline_guard


@pytest.fixture(autouse=True)
def check_offline_boundary():
    offline_guard.assert_no_violations()
    if 'ScoutSuite' in sys.modules:
        sys.modules['ScoutSuite'].ERRORS_LIST.clear()
    yield
    offline_guard.assert_no_violations()


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    result = yield
    report = result.get_result()
    if report.skipped:
        report.outcome = 'failed'
        report.longrepr = 'Offline tests must execute; runtime skip/xfail is not accepted: ' + item.nodeid
    for name, key in report.user_properties:
        if name == 'rule_case':
            if report.failed:
                verified_cases[key] = 'failed'
            elif report.when == 'call' and report.passed and verified_cases.get(key) != 'failed':
                verified_cases[key] = 'verified'


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    from tests.fixtures import fixture_inventory, read_manifest

    manifest = read_manifest()
    rows = fixture_inventory(manifest)
    for row in rows:
        row['test_status'] = verified_cases.get(row['key'], 'not_run')
    terminalreporter.section('Offline rule fixture coverage (not full service coverage)')
    for provider, untested in manifest['untested'].items():
        cases = [row for row in rows if row['provider'] == provider]
        rules = {row['rule'] for row in cases}
        verified = sum(row['test_status'] == 'verified' for row in cases)
        terminalreporter.write_line(
            f'{provider}: {len(rules)} declared rules, {verified}/{len(cases)} verified cases, '
            f'{len(untested)} untested rules')
    report = config.getoption('--offline-manifest-report')
    if report:
        evidence = {'exitstatus': int(exitstatus), 'cases': rows, 'warnings': warning_counts,
                    'untested': manifest['untested'], **shard_evidence}
        Path(report).write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
