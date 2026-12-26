"""Synthetic results and integration files for the tests of the Security Report export. Expectations come from contract v1."""
import json
from pathlib import Path


CONTRACT = Path(__file__).parents[2] / '.scratch/cloud-report-integration'
EXAMPLE = CONTRACT / 'example-v1.json'
SCHEMA = CONTRACT / 'schema-v1.json'
PUBLISHED = CONTRACT / 'sender-output-v1.json'
ACCOUNT = '111111111111'
SCAN_COUNTS = ('omitted_unattributable', 'excepted', 'review_only', 'unknown_only', 'secure', 'not_applicable')


def example():
    return json.loads(EXAMPLE.read_text(encoding='utf-8'))


def as_bytes(document):
    return json.dumps(document, ensure_ascii=False).encode('utf-8')


def finding(items=(), checked=None, level='danger', **more):
    items = list(items)
    return {'description': 'Bucket is open', 'path': 's3.buckets.id', 'level': level, 'service': 'S3',
            'dashboard_name': 'Buckets', 'items': items, 'flagged_items': len(items),
            'checked_items': len(items) if checked is None else checked,
            'rationale': 'Anybody can read it.', 'remediation': 'Close it.',
            'references': ['https://docs.example.com/a'], **more}


def observed(path, outcome='insecure', **values):
    return {'resource_path': path, 'outcome': outcome, 'evidence_policy': 'policy-v1', 'observed_attributes': values}


def evidence(*observations):
    return {'evaluation_summary': {'counts': {}, 'observations': list(observations)}}


def bucket(name, **more):
    return {'id': name, 'name': name, 'arn': f'arn:aws:s3:::{name}', **more}


def results(findings, issues=(), buckets=None, services=None, **changes):
    """A results file with the service S3. The scan is complete if there is no issue."""
    issues = list(issues)
    buckets = {name: bucket(name, public=True) for name in ('b-1', 'b-2')} if buckets is None else buckets
    return {
        'report_schema_version': 1, 'result_format': 'json', 'provider_code': 'aws', 'provider_name': 'AWS',
        'account_id': ACCOUNT, 'metadata': {}, 'service_list': ['s3'],
        'services': {'s3': {'buckets': buckets, 'findings': findings, 'filters': {}}, **(services or {})},
        'last_run': {'time': '2026-12-25 10:00:00+0200', 'version': '5.0', 'ruleset_name': 'default', 'ruleset_about': '',
                     'run_parameters': {}, 'summary': {}},
        'collection_status': {'version': 1, 'status': 'partial' if issues else 'success', 'complete': not issues,
                              'checked_items': 1, 'evidence_evaluated': True, 'compliance_verified': False, 'issues': issues},
        **changes}


def issue(scope='s3', status='denied', reason='AccessDenied', **more):
    return {'scope': scope, 'status': status, 'reason_code': reason, **more}


def write_results(folder, payload, name='results.js'):
    path = folder / name
    path.write_text('scoutsuite_results =\n' + json.dumps(payload), encoding='utf-8', newline='\n')
    return path


def counted(document):
    """The categories of rules without a finding in the file that have a number."""
    excluded = document['scan']['excluded']
    return {name: excluded[f'{name}_count'] for name in SCAN_COUNTS if excluded[f'{name}_count']}


def published_results():
    """The results behind PUBLISHED: every kind of rule, setting, gap and name that the receiver has to expect."""
    one, two, three, four = (f's3.buckets.b-{number}' for number in range(1, 5))
    buckets = {f'b-{number}': bucket(f'b-{number}', public=number == 1, grants=[{'to': 'all'}, {'to': 'team'}])
               for number in range(1, 5)}
    s3 = {
        'open-bucket': finding(
            [f'{one}.public', f'{one}.grants.0', f'{two}.grants.0'], 4, excepted_items=[f'{three}.grants.0'],
            compliance=[{'name': 'CIS Example Benchmark', 'version': '1.0.0', 'reference': '2.1'}],
            **evidence(observed(one, public=True, note='Zażółć \U0001f512'))),
        'no-log': finding([one], 4, 'warning', assessment_status='incomplete', undetermined_items=[four],
                          rationale='Without a log, nobody sees who reads.<br>Set one.'),
        'judge-it': finding([two], 1, 'review', assessment_status='review'), 'judge-nothing': finding([], 1, 'review'),
        'accepted': finding([], 1, excepted_items=[three]), 'nameless': finding(['s3.jobs.None'], 1),
        'unknown': finding([], 1, assessment_status='incomplete', undetermined_items=[four])}
    iam = {'short-password': {**finding(['iam.password_policy.length']), 'path': 'iam'},
           'old-password': {**finding([], 1), 'path': 'iam'}}
    trails = {'no-trail': {**finding(['cloudtrail.regions.eu-west-1.NotConfigured']), 'path': 'cloudtrail'},
              'nothing-there': {**finding([], 0, assessment_status='not_applicable'), 'path': 'cloudtrail'}}
    others = {'iam': {'password_policy': {'length': 8}, 'findings': iam},
              'cloudtrail': {'regions': {'eu-west-1': {'id': 'eu-west-1'}}, 'findings': trails}}
    found = results(s3, [issue(region='eu-west-1')], buckets, others, service_list=['cloudtrail', 'iam', 's3'])
    found['services']['s3']['jobs'] = {'None': {'name': 'None'}}
    return found
