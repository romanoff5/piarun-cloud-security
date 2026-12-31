"""The report that is photographed: today's templates, scripts and styles with fixed synthetic results.

The results are a file, tests/appearance/results.json, and not a new evaluation. So a new rule, a changed text of a rule or a
new version number changes no image. To make the file again after a change of the results schema:

    python tools/appearance/data.py
"""
import copy
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

RESULTS = ROOT / 'tests/appearance/results.json'
REGION = 'eu-central-1'
# The sample report of the browser gate leaves these pages empty. The addresses are reserved for documentation.
SURFACE = {
    '198.51.100.7': {
        'InstanceName': 'synthetic-web', 'PublicDnsName': 'web-1.eu-central-1.elb.amazonaws.com',
        'protocols': {'TCP': {'ports': {'443': {'cidrs': [{'CIDR': '0.0.0.0/0'}, {'CIDR': '::/0'}]},
                                        '8443': {'cidrs': [{'CIDR': '203.0.113.0/24', 'CIDRName': 'Synthetic office'}]}}}}},
    '198.51.100.8': {'protocols': {}, 'unread_security_groups': ['sg-0synthetic']},
    '10.0.0.12': {'vpc_only': True, 'protocols': {'TCP': {'ports': {'80': {'cidrs': [{'CIDR': '10.0.0.0/16'}]}}}}},
}
ISSUES = ({'status': 'denied', 'reason_code': 'AccessDenied'},)
COMPLETE = {
    'service': 'elbv2', 'region': REGION, 'status': 'complete', 'inventory_records_observed': 1, 'checked_resources': 1,
    'unknown_resources': 0, 'flagged_rule_items': 1, 'skipped_checks': 0, 'zero_findings_interpretation': 'findings present',
    'api': {'success': 12, 'absent': 1, 'denied': 0, 'failed': 0, 'unsupported': 0},
    'denied_actions': [], 'collector_gaps': [], 'collection_issues': [], 'issues_without_region': False}
PARTIAL = {
    **COMPLETE, 'service': 'accessanalyzer', 'status': 'partial', 'inventory_records_observed': 0, 'checked_resources': 0,
    'unknown_resources': 1, 'flagged_rule_items': 0, 'skipped_checks': 3, 'zero_findings_interpretation': 'not verified',
    'api': {'success': 0, 'absent': 0, 'denied': 1, 'failed': 0, 'unsupported': 0},
    'denied_actions': ['access-analyzer:ListAnalyzers'], 'collector_gaps': ['analyzers'], 'collection_issues': list(ISSUES),
    'issues_without_region': True}
MATRIX = {'scope': 'synthetic', 'status': 'partial', 'incomplete_rows': 1, 'rows_count': 2, 'rows': [PARTIAL, COMPLETE]}


def with_filled_pages(results):
    """The sample results, with content for the pages that would be empty."""
    filled = copy.deepcopy(results)
    filled['services']['elbv2']['external_attack_surface'] = SURFACE
    filled['service_groups'] = {'compute': {'summaries': {'external_attack_surface': SURFACE}}}
    filled['collection_status']['coverage_matrix'] = MATRIX
    return filled


def sample_results():
    from tools.verify_report_e2e import build_report
    with tempfile.TemporaryDirectory(prefix='report-data-') as folder:
        build_report(Path(folder))
        path, = Path(folder).glob('scoutsuite-results/scoutsuite_results_*.js')
        return json.loads(path.read_text(encoding='utf-8').split('\n', 1)[1])


def write_report(folder):
    """Write the report with the fixed results into a folder. Return the path of the page."""
    from ScoutSuite.output.html import ScoutReport
    results = json.loads(RESULTS.read_text(encoding='utf-8'))
    report = ScoutReport('aws', report_name='appearance', report_dir=str(folder), result_format='json')
    return Path(report.save(results, {}, force_write=True))


if __name__ == '__main__':
    text = json.dumps(with_filled_pages(sample_results()), indent=1, sort_keys=True)
    RESULTS.write_text(text + '\n', encoding='utf-8', newline='\n')
    print(f'{RESULTS.relative_to(ROOT).as_posix()}: {len(text):,} characters')
