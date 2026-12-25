"""Results schema 1 as observed in generated reports: what a reader may rely on. See docs/pci/EXTERNAL-CONTRACTS.md."""

TOP_LEVEL = {'account_id': str, 'collection_status': dict, 'last_run': dict, 'metadata': dict, 'provider_code': str,
             'provider_name': str, 'report_schema_version': int, 'result_format': str, 'service_list': list, 'services': dict}
LAST_RUN = {'ruleset_about': str, 'ruleset_name': str, 'run_parameters': dict, 'summary': dict, 'time': str, 'version': str}
COLLECTION = {'version': int, 'status': str, 'complete': bool, 'checked_items': int, 'evidence_evaluated': bool,
              'compliance_verified': bool, 'issues': list}
ISSUE = {'status': str, 'scope': str, 'reason_code': str}
FINDING = {'description': str, 'path': str, 'level': str, 'service': str, 'items': list, 'checked_items': int,
           'flagged_items': int, 'dashboard_name': str}
LEVELS = {'danger', 'warning', 'review'}
ASSESSMENT = {None, 'incomplete', 'not_applicable', 'review'}


def _field_problems(where, record, fields):
    if not isinstance(record, dict):
        return [f'{where}: not an object']
    return [f'{where}.{name}: expected {kind.__name__}' for name, kind in fields.items()
            if type(record.get(name)) is not kind]


def _finding_problems(where, finding, service):
    problems = _field_problems(where, finding, FINDING)
    if problems:
        return problems
    checks = (
        (finding['level'] in LEVELS, 'level'),
        (finding.get('assessment_status') in ASSESSMENT, 'assessment_status'),
        (finding['flagged_items'] == len(finding['items']), 'flagged_items is not the number of items'),
        (all(isinstance(item, str) and item.split('.')[0] == service for item in finding['items']), 'item path'),
    )
    return [f'{where}: {name}' for passed, name in checks if not passed]


def schema_problems(results):
    """Everything in which a payload differs from schema 1. Additional fields are allowed."""
    problems = _field_problems('results', results, TOP_LEVEL)
    if problems:
        return problems
    if results['report_schema_version'] != 1:
        problems.append('results.report_schema_version: not 1')
    problems += _field_problems('last_run', results['last_run'], LAST_RUN)
    problems += _field_problems('collection_status', results['collection_status'], COLLECTION)
    for number, issue in enumerate(results['collection_status'].get('issues') or []):
        problems += _field_problems(f'issue {number}', issue, ISSUE)
    for service, data in results['services'].items():
        for rule, finding in ((data or {}).get('findings') or {}).items():
            problems += _finding_problems(f'{service}/{rule}', finding, service)
    return problems
