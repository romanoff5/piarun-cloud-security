"""Take over services from an earlier report, together with everything that report knew to be missing."""
# Issues raised while evaluating one rule; they mark that rule only, never its sibling rules.
RULE_EVALUATION_REASON_CODES = frozenset(('RuleEvidenceUnknown', 'RuleEvaluation'))
UNKNOWN_STATUS = {'status': 'partial', 'reason_code': 'EarlierReportWithoutStatus'}
# Rules run again over the data of the earlier report, so their numbers are the present ones.
EVALUATED_NOW = ('checked_resources', 'unknown_resources', 'not_applicable_resources', 'flagged_rule_items')


def _issues_by_service(provider, services, report):
    """(service, issue) for every gap that concerns one of the services. A report without a status knows nothing."""
    status = report.get('collection_status')
    if not isinstance(status, dict) or not isinstance(status.get('issues'), list):
        return [(service, UNKNOWN_STATUS) for service in services]
    aliases = getattr(provider, 'COLLECTION_SCOPE_ALIASES', {})
    found = []
    for issue in status['issues']:
        if issue.get('reason_code') in RULE_EVALUATION_REASON_CODES:
            continue  # The rules run again and record it again.
        if issue.get('scope') == 'assessment':  # An error of the earlier run that no service was named for.
            found += [(service, issue) for service in services]
        elif aliases.get(issue.get('scope'), issue.get('scope')) in services:
            found.append((issue['scope'], issue))
    return found


def _collection_times(services, report):
    """When each service was collected. Services that the report itself had taken over keep their first time."""
    first, time = report.get('services_from_earlier_run') or {}, (report.get('last_run') or {}).get('time')
    return {service: first.get(service, time) for service in services}


def take_over_services(provider, context, report):
    """Add the services of an earlier report that this run did not collect, with their gaps.

    The results say in `services_from_earlier_run` when each of them was collected. Returns the rows of the earlier coverage
    matrix that describe these services.
    """
    services = [service for service in report['service_list'] if service not in provider.service_list]
    data = {service: report['services'][service] for service in services}
    for scope, issue in _issues_by_service(provider, services, report):
        context.record_collection_issue(issue['status'], scope, issue['reason_code'], issue.get('region'))
    provider.service_list.extend(services)
    provider.services.update(data)
    provider.services_from_earlier_run = _collection_times(services, report)
    matrix = (report.get('collection_status') or {}).get('coverage_matrix') or {}
    return [row for row in matrix.get('rows') or [] if row.get('service') in services]


def services_read_now(provider, fetch_local):
    """The services that this run collected itself, or None if nothing in the results is from an earlier report."""
    if fetch_local:
        return frozenset()
    earlier = getattr(provider, 'services_from_earlier_run', None)
    return frozenset(provider.service_list).difference(earlier) if earlier else None


def restore_report(provider, context, report):
    """Continue with a saved report instead of collected data. Returns its coverage matrix, if it has one."""
    for key, value in report.items():
        setattr(provider, key, value)
    status = report.get('collection_status')
    if not isinstance(status, dict):
        context.record_collection_issue(scope='assessment', **UNKNOWN_STATUS)
        return None
    return status.get('coverage_matrix')


def _merged(earlier, present):
    row = {**earlier, **{field: present[field] for field in EVALUATED_NOW if field in present}}
    if row['status'] == 'OBSERVED_COMPLETE' and row['unknown_resources']:
        row['status'] = 'PARTIAL'
    row['zero_findings_interpretation'] = (
        'FINDINGS_OBSERVED' if row['flagged_rule_items'] else
        'NO_FINDINGS_OBSERVED' if row['status'] == 'OBSERVED_COMPLETE' else 'NOT_VERIFIED_CLEAN')
    return row


def restore_coverage(matrix, earlier_rows):
    """Describe services that were taken over by their earlier rows: this run made no request for them."""
    services = {row['service'] for row in earlier_rows}
    present = {(row['service'], row['region']): row for row in matrix['rows']}
    rows = [row for row in matrix['rows'] if row['service'] not in services]
    rows += [_merged(row, present.get((row['service'], row['region']), {})) for row in earlier_rows]
    matrix['rows'] = sorted(rows, key=lambda row: row['service'])
    matrix['rows_count'] = len(rows)
    matrix['incomplete_rows'] = sum(1 for row in rows if row['status'] != 'OBSERVED_COMPLETE')
    matrix['complete'] = bool(rows) and not matrix['incomplete_rows']
    matrix['status'] = 'observed_complete' if matrix['complete'] else 'partial'
