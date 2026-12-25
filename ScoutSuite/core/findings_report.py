"""Read findings out of a saved report: one row per finding, and a comparison of two reports.

Works on saved RESULTS only: no provider, credentials or network. Rows keep real identifiers, so
exports are as confidential as the report itself.
"""
import csv
import datetime
import hashlib
import io
import json
from pathlib import Path

from ScoutSuite.core.processingengine import RULE_EVALUATION_REASON_CODES
from ScoutSuite.output.result_encoder import SqlLiteEncoder, validate_results

ROW_SCHEMA = 'scoutsuite-finding-row-v1'
COMPARISON_SCHEMA = 'scoutsuite-findings-comparison-v1'
COLUMNS = (
    'status', 'level', 'provider', 'account_id', 'service', 'region', 'rule_id', 'title', 'resource_name',
    'resource_id', 'resource_arn', 'resource_path', 'confidence', 'verification', 'evidence', 'reasons',
    'remediation', 'references', 'controls', 'scan_time')
# Row status. Only "flagged" is a finding; no row at all is not proof that a resource is secure.
FLAGGED, UNKNOWN, EXCEPTED, NOT_ASSESSED = 'flagged', 'unknown', 'excepted', 'not_assessed'
# Services whose inventory is collected through another service, so its gaps count too.
SHARED_COLLECTION = {'vpc': ('ec2',)}
PROVIDER_NAMES = {'aws': 'AWS', 'azure': 'MS Azure', 'gcp': 'GCP'}


def load_results(path):
    """Load a RESULTS file: .js or .json text, or an SQLite .db report."""
    path = Path(path)
    if path.suffix.lower() == '.db':
        return SqlLiteEncoder().load_from_file('RESULTS', str(path))
    text = path.read_text(encoding='utf-8')
    if not text.lstrip().startswith('{'):
        first, _, text = text.partition('\n')
        if first.strip() != 'scoutsuite_results =':
            raise ValueError('Not a results file of this scanner')
    payload = validate_results(json.loads(text))
    if not isinstance(payload.get('services'), dict) or not isinstance(payload.get('provider_code'), str):
        raise ValueError('Not a results file of this scanner')
    return payload


def _walk(services, path):
    """Yield the objects along a finding path. Keys may contain dots, so the longest match is tried last."""
    parts, node, start = path.split('.'), services, 0
    while start < len(parts):
        if isinstance(node, list):
            if not parts[start].isdecimal() or int(parts[start]) >= len(node):
                return
            node, start = node[int(parts[start])], start + 1
        elif isinstance(node, dict):
            for end in range(start + 1, len(parts) + 1):
                key = '.'.join(parts[start:end])
                if key in node:
                    node, start = node[key], end
                    break
            else:
                return
        else:
            return
        yield '.'.join(parts[:start]), node


def _identity(services, path):
    """Name, id and ARN of the closest object on the path that has them."""
    result = {'resource_name': '', 'resource_id': '', 'resource_arn': ''}
    for prefix, node in _walk(services, path):
        if not isinstance(node, dict) or prefix.count('.') < 2:
            continue
        name, arn = node.get('name'), node.get('arn')
        if isinstance(name, str) and name or isinstance(arn, str) and arn:
            identifier = node.get('id')
            result = {'resource_name': name if isinstance(name, str) else '',
                      'resource_id': identifier if isinstance(identifier, str) else '',
                      'resource_arn': arn if isinstance(arn, str) else ''}
    return result


def region_of(path):
    parts = path.split('.')
    return parts[2] if len(parts) > 2 and parts[1] == 'regions' else ''


def _text(value):
    return value if isinstance(value, str) else ''


def _closest(path, known):
    """The key of ``known`` that is the path itself or its closest parent."""
    while path:
        if path in known:
            return path
        path = path.rpartition('.')[0]
    return None


def _finding_rows(results, service, rule, finding):
    summary = finding.get('evaluation_summary') if isinstance(finding.get('evaluation_summary'), dict) else {}
    observations = {row['resource_path']: row for row in summary.get('observations') or []
                    if isinstance(row, dict) and isinstance(row.get('resource_path'), str)}
    cards = {row['resource_path']: row for row in finding.get('finding_cards') or []
             if isinstance(row, dict) and isinstance(row.get('resource_path'), str)}
    overall = finding.get('confidence_assessment') if isinstance(finding.get('confidence_assessment'), dict) else {}
    references = [value for value in finding.get('references') or [] if isinstance(value, str)]
    controls = [f"{row.get('benchmark_id')} {row.get('benchmark_version')} {row.get('control_id')}"
                for row in finding.get('standard_mappings') or [] if isinstance(row, dict)]

    def row(status, path):
        source = _closest(path, observations)
        card = cards.get(source) or {}
        identity = _identity(results['services'], path) if path else {
            'resource_name': '', 'resource_id': '', 'resource_arn': ''}
        for key, value in (observations.get(source, {}).get('resource_identity') or {}).items():
            if key in identity and isinstance(value, str) and value:
                identity[key] = value
        return {
            'status': status, 'level': _text(finding.get('level')), 'provider': results['provider_code'],
            'account_id': str(results.get('account_id') or ''), 'service': service, 'region': region_of(path),
            'rule_id': rule, 'title': _text(finding.get('description')), **identity, 'resource_path': path,
            'confidence': _text(card.get('confidence') or overall.get('confidence')),
            'verification': _text(card.get('verification_status') or overall.get('verification_status')),
            'evidence': _text(observations.get(source, {}).get('outcome')),
            'reasons': list(card.get('reason_codes') or overall.get('reason_codes') or []),
            'remediation': _text(finding.get('remediation')), 'references': references, 'controls': controls,
            'scan_time': _text((results.get('last_run') or {}).get('time')),
        }

    items = [item for item in finding.get('items') or [] if isinstance(item, str)]
    explained = {_closest(item, observations) for item in items}
    for item in items:
        yield row(FLAGGED, item)
    for item in finding.get('excepted_items') or []:
        yield row(EXCEPTED, item)
    unknown = 0
    for path, observation in observations.items():
        if path in explained:
            continue
        if observation.get('outcome') == 'unknown':
            unknown += 1
            yield row(UNKNOWN, path)
    if finding.get('assessment_status') == 'incomplete' and not unknown:
        yield row(NOT_ASSESSED, '')


def finding_rows(results):
    """Every finding row of a report, in a stable order."""
    rows = []
    for service, data in results['services'].items():
        findings = data.get('findings') if isinstance(data, dict) else None
        for rule, finding in (findings or {}).items():
            if isinstance(finding, dict):
                rows.extend(_finding_rows(results, service, rule, finding))
    return sorted(rows, key=lambda row: (row['service'], row['rule_id'], row['resource_path'], row['status']))


# --- Export formats ---

def to_jsonl(rows, results):
    return ''.join(json.dumps({'schema': ROW_SCHEMA, **row}, ensure_ascii=False) + '\n' for row in rows)


def _cell(value):
    text = '; '.join(value) if isinstance(value, list) else str(value)
    # Resource names are untrusted. A leading quote stops a spreadsheet from running them as a formula.
    return "'" + text if text[:1] in ('=', '+', '-', '@', '\t', '\r') else text


def to_csv(rows, results):
    output = io.StringIO()
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(COLUMNS)
    writer.writerows([_cell(row[column]) for column in COLUMNS] for row in rows)
    return output.getvalue()


def _fingerprint(row):
    value = '|'.join((row['provider'], row['account_id'], row['service'], row['rule_id'], row['resource_path']))
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def _message(row):
    subject = row['resource_arn'] or row['resource_name'] or row['resource_path'] or row['service']
    prefix = {UNKNOWN: 'Not enough evidence: ', NOT_ASSESSED: 'Not fully assessed: '}.get(row['status'], '')
    return f"{prefix}{row['title']}: {subject}"


def to_sarif(rows, results):
    """SARIF 2.1.0. Resources are logical locations, because a cloud resource has no source file."""
    rules, order, results_out = {}, {}, []
    for row in rows:
        rule = f"{row['service']}/{row['rule_id']}"
        if rule not in rules:
            order[rule] = len(order)
            rules[rule] = {
                'id': rule, 'shortDescription': {'text': row['title'] or rule},
                'help': {'text': row['remediation'] or 'No remediation text.'},
                'defaultConfiguration': {'level': {'danger': 'error', 'warning': 'warning'}.get(row['level'], 'note')},
                **({'helpUri': row['references'][0]} if row['references'] else {})}
        # SARIF allows a level other than "none" only for kind "fail".
        kind = ('open' if row['status'] in (UNKNOWN, NOT_ASSESSED) else
                'fail' if row['level'] in ('danger', 'warning') else 'review')
        name = row['resource_arn'] or row['resource_path'] or row['service']
        item = {
            'ruleId': rule, 'ruleIndex': order[rule], 'kind': kind,
            'level': rules[rule]['defaultConfiguration']['level'] if kind == 'fail' else 'none',
            'message': {'text': _message(row)},
            'locations': [{'logicalLocations': [{'fullyQualifiedName': name, 'kind': 'resource'}]}],
            'partialFingerprints': {'scoutsuiteFinding/v1': _fingerprint(row)},
            'properties': {key: row[key] for key in (
                'status', 'account_id', 'region', 'resource_name', 'resource_path', 'confidence', 'verification')}}
        if row['status'] == EXCEPTED:
            item['suppressions'] = [{'kind': 'external', 'justification': 'Piarun Cloud Security exception'}]
        results_out.append(item)
    version = str((results.get('last_run') or {}).get('version') or 'unknown')
    return json.dumps({
        '$schema': 'https://json.schemastore.org/sarif-2.1.0.json', 'version': '2.1.0',
        'runs': [{'tool': {'driver': {'name': 'Piarun Cloud Security', 'version': version, 'rules': list(rules.values())}},
                  'results': results_out}]}, indent=1, ensure_ascii=False) + '\n'


def _epoch_milliseconds(text):
    for layout in ('%Y-%m-%d %H:%M:%S%z', '%Y-%m-%d %H:%M:%S.%f%z'):
        try:
            return int(datetime.datetime.strptime(text, layout).timestamp() * 1000)
        except ValueError:
            continue
    raise ValueError('The report has no usable scan time')


def to_ocsf(rows, results):
    """OCSF 1.3.0 Compliance Finding events (class 2003, cloud profile), one JSON object per line."""
    run = results.get('last_run') or {}
    time = _epoch_milliseconds(_text(run.get('time'))) if rows else 0
    lines = []
    for row in rows:
        confirmed = row['status'] in (FLAGGED, EXCEPTED)
        name = row['resource_name'] or row['resource_id'] or row['resource_path']
        event = {
            'activity_id': 1, 'category_uid': 2, 'class_uid': 2003, 'type_uid': 200301, 'time': time,
            'severity_id': {'danger': 4, 'warning': 3, 'review': 1}.get(row['level'], 0),
            'status_id': 3 if row['status'] == EXCEPTED else 1,
            'message': _message(row),
            'confidence_id': {'LOW': 1, 'MEDIUM': 2, 'HIGH': 3}.get(row['confidence'], 0),
            'compliance': {
                # A missing answer stays Unknown and is never reported as Pass.
                'status_id': 0 if not confirmed else 3 if row['level'] in ('danger', 'warning') else 2,
                'control': row['rule_id'],
                'standards': row['controls'] or ['Piarun Cloud Security ruleset ' + (_text(run.get('ruleset_name')) or 'unknown')]},
            'finding_info': {'uid': _fingerprint(row), 'title': row['title'] or row['rule_id']},
            'metadata': {'version': '1.3.0', 'profiles': ['cloud'], 'product': {
                'name': 'Piarun Cloud Security', 'vendor_name': 'Piarun', 'version': str(run.get('version') or 'unknown')}},
            'cloud': {'provider': PROVIDER_NAMES.get(row['provider'], row['provider']),
                      **({'account': {'uid': row['account_id']}} if row['account_id'] else {}),
                      **({'region': row['region']} if row['region'] else {})},
            'unmapped': {key: row[key] for key in ('status', 'service', 'resource_path', 'verification', 'reasons')}}
        if name:
            event['resources'] = [{'name': name, **({'uid': row['resource_arn']} if row['resource_arn'] else {})}]
        if row['remediation']:
            event['remediation'] = {'desc': row['remediation'], 'references': row['references']}
        lines.append(json.dumps(event, ensure_ascii=False) + '\n')
    return ''.join(lines)


FORMATS = {'jsonl': to_jsonl, 'csv': to_csv, 'sarif': to_sarif, 'ocsf': to_ocsf}


# --- Comparison ---

NEW, RESOLVED, CHANGED, UNCHANGED = 'new', 'resolved', 'changed', 'unchanged'
NOW_EXCEPTED, NOT_ASSESSABLE, FIRST_ASSESSED = 'now_excepted', 'no_longer_assessable', 'first_assessed'
CHANGES = (NEW, FIRST_ASSESSED, CHANGED, NOT_ASSESSABLE, NOW_EXCEPTED, RESOLVED, UNCHANGED)


class _Coverage:
    """Tells whether a report looked at a resource that its rule did not flag."""

    def __init__(self, results):
        self.services = results['services']
        status = results.get('collection_status')
        self.known = isinstance(status, dict)
        aliases = {}
        if results['provider_code'] == 'aws':
            from ScoutSuite.providers.aws.provider import AWSProvider
            aliases = AWSProvider.COLLECTION_SCOPE_ALIASES
        self.gaps = {}
        for issue in (status.get('issues') or []) if self.known else []:
            if issue.get('reason_code') not in RULE_EVALUATION_REASON_CODES:
                scope = aliases.get(issue.get('scope'), issue.get('scope'))
                self.gaps.setdefault(scope, set()).add(issue.get('region') or 'global')
        self._evidence = {}

    def _finding(self, service, rule):
        data = self.services.get(service)
        finding = (data.get('findings') or {}).get(rule) if isinstance(data, dict) else None
        return finding if isinstance(finding, dict) else None

    def _paths(self, service, rule, finding):
        if (service, rule) not in self._evidence:
            summary = finding.get('evaluation_summary')
            rows = summary.get('observations') if isinstance(summary, dict) else None
            self._evidence[service, rule] = {row.get('resource_path'): row.get('outcome') for row in rows or []}
        return self._evidence[service, rule]

    def missing(self, service, rule, path):
        """The reason why "not flagged" proves nothing here, or an empty string."""
        finding = self._finding(service, rule)
        if finding is None:
            return 'rule_not_evaluated'
        region = region_of(path)
        if region and region not in (self.services[service].get('regions') or {}):
            return 'region_not_scanned'
        evidence = self._paths(service, rule, finding)
        source = _closest(path, evidence)
        if source:
            return 'evidence_unknown' if evidence[source] == 'unknown' else 'evidence_still_insecure'
        if not self.known:
            return 'collection_status_missing'
        for scope in (service, 'assessment', *SHARED_COLLECTION.get(service, ())):
            regions = self.gaps.get(scope, ())
            if regions and (not region or 'global' in regions or region in regions):
                return 'collection_incomplete'
        if finding.get('assessment_status') == 'incomplete' and 'unknown' not in evidence.values():
            return 'rule_incomplete'
        return ''


def compare_results(before, after):
    """Classify every flagged item of two reports of the same account.

    An item is resolved only when the later report shows that it looked: the rule ran, the Region was
    scanned, and the service was collected without a gap. Otherwise it is no longer assessable.
    """
    for key in ('provider_code', 'account_id'):
        if not before.get(key) or before.get(key) != after.get(key):
            raise ValueError(f'The reports have a different or missing {key}')
    old, new = ({(row['service'], row['rule_id'], row['resource_path']): row
                 for row in finding_rows(results) if row['status'] == FLAGGED} for results in (before, after))
    excepted = {(row['service'], row['rule_id'], row['resource_path'])
                for row in finding_rows(after) if row['status'] == EXCEPTED}
    looked_before, looked_after = _Coverage(before), _Coverage(after)
    rows = []
    for key in sorted(set(old) | set(new)):
        service, rule, path = key
        first, second, reason, changes = old.get(key), new.get(key), '', {}
        if first and second:
            changes = {name: [first[name], second[name]] for name in ('level', 'confidence', 'verification')
                       if first[name] != second[name]}
            change = CHANGED if changes else UNCHANGED
        elif second:
            reason = looked_before.missing(service, rule, path)
            change = FIRST_ASSESSED if reason else NEW
        elif key in excepted:
            change = NOW_EXCEPTED
        else:
            reason = looked_after.missing(service, rule, path)
            change = NOT_ASSESSABLE if reason else RESOLVED
            if change == RESOLVED:
                there = [max((len(prefix) for prefix, _ in _walk(results['services'], path)), default=0)
                         for results in (before, after)]
                reason = 'no_longer_matches' if there[1] >= there[0] else 'resource_or_setting_removed'
        rows.append({'change': change, 'reason': reason, 'changes': changes, **(second or first)})
    runs = [results.get('last_run') or {} for results in (before, after)]
    warnings = [f'{name} differs: {runs[0].get(key)} -> {runs[1].get(key)}'
                for name, key in (('Scanner version', 'version'), ('Ruleset', 'ruleset_name'))
                if runs[0].get(key) != runs[1].get(key)]
    if _text(runs[0].get('time')) > _text(runs[1].get('time')):
        warnings.append('The first report is newer than the second')
    return {'schema': COMPARISON_SCHEMA, 'provider': after['provider_code'], 'account_id': str(after['account_id']),
            'before': _text(runs[0].get('time')), 'after': _text(runs[1].get('time')), 'warnings': warnings,
            'counts': {change: sum(row['change'] == change for row in rows) for change in CHANGES}, 'items': rows}
