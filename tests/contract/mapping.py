"""Help for the tests of piarun.contracts: strict comparison, a small report with every field, and expected corrections."""
import copy
import json

from piarun.contracts import from_schema_1, to_schema_1


BUCKETS = 's3.buckets'
ELEMENT = f'{BUCKETS}.b-2.grants.0'


def strict(value):
    """Text that is equal only if values and types are. The order of names has no meaning."""
    return json.dumps(value, sort_keys=True)


def there_and_back(payload):
    saved = from_schema_1(copy.deepcopy(payload))
    return to_schema_1(saved.results, saved.carried)


def model(payload):
    return from_schema_1(payload).results


def rule_data(payload, rule):
    return payload['services']['s3']['findings'][rule]


def _finding(level, items, checked, **more):
    return {'description': 'Synthetic rule', 'path': 's3.buckets.id', 'level': level, 'service': 'S3',
            'dashboard_name': 'Buckets', 'items': items, 'flagged_items': len(items), 'checked_items': checked,
            'rationale': 'why', 'references': ['https://a'], 'remediation': 'how', **more}


def _findings():
    observations = [
        {'resource_path': f'{BUCKETS}.{name}', 'outcome': outcome, 'evidence_policy': 'p', 'observed_attributes': values}
        for name, outcome, values in (('b-1', 'insecure', {'name': 'b-1'}), ('b-3', 'unknown', {}))]
    counts = {'secure': 1, 'insecure': 1, 'unknown': 1, 'not_applicable': 1}
    return {
        'evidence': _finding('danger', [f'{BUCKETS}.b-1.versioning'], 4, assessment_status='incomplete',
                             evaluation_summary={'counts': counts, 'observations': observations}),
        'excepted': _finding('warning', [ELEMENT], 3, item_keys=['k1:0123'], excepted_items=[f'{BUCKETS}.b-1.grants.0'],
                             uncertain_exceptions=[f'{BUCKETS}.b-1.grants.0']),
        'undetermined': _finding('warning', [], 3, assessment_status='incomplete', undetermined_items=[f'{BUCKETS}.b-3']),
        'judged': _finding('review', [], 0, assessment_status='incomplete')}


def report():
    """A report with every field that docs/pci/EXTERNAL-CONTRACTS.md names, with one gap."""
    buckets = {name: {'id': name, 'name': name, 'arn': f'arn:aws:s3:::{name}', 'tags': {'team': 'a'},
                      'grants': [{'to': 'all'}]} for name in ('b-1', 'b-2', 'b-3')}
    volume = {'vol-1': {'id': 'vol-1', 'encrypted': True}}
    regions = {'eu-west-1': {'id': 'eu-west-1', 'vpcs': {'vpc-1': {'arn': 'arn:vpc', 'volumes': volume}}}}
    return {
        'report_schema_version': 1, 'result_format': 'json', 'provider_code': 'aws', 'provider_name': 'AWS',
        'partition': 'aws', 'account_id': '111111111111', 'metadata': {'view': 1}, 'service_list': ['ec2', 's3'],
        'services_from_earlier_run': {'ec2': '2026-01-01 00:00:00+0000'},
        'last_run': {'time': '2026-12-25 10:00:00+0000', 'version': '1', 'ruleset_name': 'default', 'ruleset_about': 'about',
                     'run_parameters': {'services': []}, 'summary': {'s3': {'flagged_items': 2}}},
        'collection_status': {
            'version': 1, 'status': 'partial', 'complete': False, 'checked_items': 10, 'evidence_evaluated': True,
            'compliance_verified': False,
            'issues': [{'scope': 's3', 'status': 'denied', 'reason_code': 'AccessDenied', 'region': 'global'}]},
        'services': {'s3': {'buckets': buckets, 'buckets_count': 3, 'filters': {}, 'findings': _findings()},
                     'ec2': {'regions': regions, 'filters': {}, 'findings': {}}}}


def _same_elements(computed, saved, fields):
    """The same list in another order, compared by the fields that the model knows."""
    def known(rows):
        return sorted(strict({name: row.get(name) for name in fields} if isinstance(row, dict) else row) for row in rows)

    return known(computed) == known(saved)


# The ruleset gives the level and no policy does, so the report has no status (X-103).
REVIEW_BY_LEVEL = ('cloudformation-stack-with-role', 'iam-password-policy-expiration-threshold',
                   'iam-password-policy-no-expiration', 'route53-domain-transferlock-not-authorized')


def is_expected(path, computed, saved):
    """Whether today's reports may differ from the model here.

    Order of gaps and services has no meaning. A report without evidence policies does not say that nothing was applicable, and
    does not call a finding incomplete because of a gap that another rule left. Counts of evidence policies count objects, and
    checked_items counts evaluations; an observation can name a part of the object. Unknown items are sometimes not counted.
    """
    name = path[-1]
    if name in ('issues', 'service_list'):
        return _same_elements(computed, saved, ('scope', 'status', 'reason_code', 'region'))
    if name == 'assessment_status':
        if computed == 'review':
            return path[3] in REVIEW_BY_LEVEL and repr(saved) == 'MISSING'
        return computed in ('not_applicable', 'incomplete') and repr(saved) == 'MISSING'
    if name == 'checked_items':
        return computed > saved
    return path[4:5] == ('evaluation_summary',) and (path[5] == 'observations' or path[5] == 'counts')
