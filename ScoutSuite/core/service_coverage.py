"""Apply the coverage matrix to the results: one Region without complete data ends every claim that a service is clean."""


def _has_nothing_flagged(finding):
    return isinstance(finding, dict) and not finding.get('flagged_items') and finding.get('assessment_status') != 'incomplete'


def _mark_incomplete(details, findings):
    """The service and every rule that found nothing are incomplete. Findings and the detail for each Region stay."""
    if details.get('status') in ('passed', 'not_in_use'):
        details['status'] = 'incomplete'
    for finding in filter(_has_nothing_flagged, findings.values()):
        finding['assessment_status'] = 'incomplete'
        details['incomplete_rules'] = details.get('incomplete_rules', 0) + 1


def apply_matrix(provider, matrix):
    """Keep the matrix in the results, and take back what it does not support. Also for a saved report."""
    provider.collection_status['coverage_matrix'] = matrix
    if not matrix.get('complete'):
        provider.collection_status.update(complete=False, status='partial')
    by_service = {}
    for row in matrix.get('rows') or []:
        by_service.setdefault(row['service'], set()).add(row['status'])
    for service, details in provider.last_run.get('summary', {}).items():
        statuses = by_service.get(service, set())
        if 'SKIPPED' in statuses:
            details.update(coverage_status='skipped', status='not_assessed')
        elif statuses - {'OBSERVED_COMPLETE'}:
            details['coverage_status'] = 'incomplete'
            _mark_incomplete(details, (provider.services.get(service) or {}).get('findings', {}))
        else:
            details['coverage_status'] = 'observed_complete' if statuses else 'not_assessed'
