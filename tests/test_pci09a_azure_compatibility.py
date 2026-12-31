"""Pinned synthetic receipts for the Azure compatibility route."""

import json
from pathlib import Path
import re

import pytest

from ScoutSuite.bridge.rulesets import Ruleset
from tests.contract import adapter_current as scanner
from tests.contract.other_accounts import azure_storage_account
from tests.contract.schema import schema_problems


@pytest.fixture(scope='module')
def receipt():
    path = Path(__file__).parent / 'data/characterization/azure-foundation.json'
    return json.loads(path.read_text(encoding='utf-8'))


def test_historical_ruleset_loads_with_unique_finding_ids():
    ruleset = Ruleset('azure', 'default')
    assert not ruleset.problems
    assert len({rule.id for rule in ruleset.rules}) == len(ruleset.rules) == 84
    assert sum(bool(rule.arguments) for rule in ruleset.rules) == 14


@pytest.mark.parametrize('profile', ['cis-1.0.0', 'cis-1.1.0', 'cis-1.2.0'])
def test_a_retired_ruleset_is_an_error_and_not_another_ruleset(profile):
    """The owner retired the old CIS versions (E-91)."""
    with pytest.raises(FileNotFoundError, match=profile):
        Ruleset('azure', profile)


@pytest.mark.parametrize('result_format', ['json', 'sqlite'])
def test_legacy_storage_report_preserves_evidence_and_template(tmp_path, result_format, receipt):
    account = azure_storage_account('plain', https_only=False)
    scan = scanner.scan_azure_storage([account], tmp_path, result_format=result_format)
    assert scan.exit_code == 0
    expected, opposite = ('js', 'db') if result_format == 'json' else ('db', 'js')
    assert scan.results_file(expected) is not None
    assert scan.results_file(opposite) is None
    payload = scan.results()
    assert schema_problems(payload) == []
    assert payload['report_schema_version'] == receipt['schema_version']
    assert payload['services'][receipt['service']]['findings'][receipt['rule']]['items'] == [receipt['item']]
    html = (tmp_path / 'synthetic.html').read_text(encoding='utf-8')
    template = re.escape(receipt['html_template'])
    storage_template = re.search(rf'<script id="{template}"[^>]*>(.*?)</script>', html, re.DOTALL)
    assert storage_template
    assert '{{name}}' in storage_template[1] and '{{{name}}}' not in storage_template[1]


def test_legacy_storage_exception_survives_report_round_trip(tmp_path, receipt):
    exceptions = {receipt['service']: {receipt['rule']: [receipt['item']]}}
    source = tmp_path / 'accepted.js'
    source.write_text('exceptions =\n' + json.dumps(exceptions), encoding='utf-8')
    account = azure_storage_account('plain', https_only=False)
    run = scanner.scan_azure_storage([account], tmp_path, exceptions=str(source))
    finding = run.results()['services'][receipt['service']]['findings'][receipt['rule']]
    assert run.exit_code == 0
    assert finding['items'] == []
    assert finding['excepted_items'] == [receipt['item']]
    saved = tmp_path / 'scoutsuite-results/scoutsuite_exceptions_synthetic.js'
    assert json.loads(saved.read_text(encoding='utf-8').partition('\n')[2]) == exceptions
