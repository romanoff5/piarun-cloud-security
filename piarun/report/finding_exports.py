"""SARIF, OCSF, CSV and JSON Lines exports of finding rows."""
import csv
import datetime
import hashlib
import io
import json

from piarun.report.findings import COLUMNS, EXCEPTED, FLAGGED, NOT_ASSESSED, ROW_SCHEMA, UNKNOWN, text


PROVIDER_NAMES = {'aws': 'AWS', 'azure': 'MS Azure', 'gcp': 'GCP'}
SARIF_LEVELS = {'danger': 'error', 'warning': 'warning'}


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


def _fingerprint(row, item=None):
    value = '|'.join((row['provider'], row['account_id'], row['service'], row['rule_id'], item or row['resource_path']))
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def _message(row):
    subject = row['resource_arn'] or row['resource_name'] or row['resource_path'] or row['service']
    prefix = {UNKNOWN: 'Not enough evidence: ', NOT_ASSESSED: 'Not fully assessed: '}.get(row['status'], '')
    return f"{prefix}{row['title']}: {subject}"


def _sarif_rule(row, rule):
    return {'id': rule, 'shortDescription': {'text': row['title'] or rule},
            'help': {'text': row['remediation'] or 'No remediation text.'},
            'defaultConfiguration': {'level': SARIF_LEVELS.get(row['level'], 'note')},
            **({'helpUri': row['references'][0]} if row['references'] else {})}


def _sarif_result(row, rule, index, rule_level):
    # SARIF allows a level other than "none" only for kind "fail".
    severity = SARIF_LEVELS.get(row['level'])
    kind = ('open' if row['status'] in (UNKNOWN, NOT_ASSESSED) else 'fail' if severity else 'review')
    name = row['resource_arn'] or row['resource_path'] or row['service']
    item = {
        'ruleId': rule, 'ruleIndex': index, 'kind': kind, 'level': rule_level if kind == 'fail' else 'none',
        'message': {'text': _message(row)},
        'locations': [{'logicalLocations': [{'fullyQualifiedName': name, 'kind': 'resource'}]}],
        'partialFingerprints': {
            'scoutsuiteFinding/v1': _fingerprint(row), 'scoutsuiteFinding/v2': _fingerprint(row, row['resource_key'])},
        'properties': {key: row[key] for key in (
            'status', 'account_id', 'region', 'resource_name', 'resource_path', 'confidence', 'verification')}}
    if row['status'] == EXCEPTED:
        item['suppressions'] = [{'kind': 'external', 'justification': 'Piarun Cloud Security exception'}]
    return item


def to_sarif(rows, results):
    """SARIF 2.1.0 uses logical resource locations."""
    rules, indexes, findings = [], {}, []
    for row in rows:
        rule = f"{row['service']}/{row['rule_id']}"
        if rule not in indexes:
            indexes[rule] = len(rules)
            rules.append(_sarif_rule(row, rule))
        index = indexes[rule]
        findings.append(_sarif_result(row, rule, index, rules[index]['defaultConfiguration']['level']))
    version = str((results.get('last_run') or {}).get('version') or 'unknown')
    return json.dumps({
        '$schema': 'https://json.schemastore.org/sarif-2.1.0.json', 'version': '2.1.0',
        'runs': [{'tool': {'driver': {'name': 'Piarun Cloud Security', 'version': version, 'rules': rules}},
                  'results': findings}]}, indent=1, ensure_ascii=False) + '\n'


def _epoch_milliseconds(text):
    for layout in ('%Y-%m-%d %H:%M:%S%z', '%Y-%m-%d %H:%M:%S.%f%z'):
        try:
            return int(datetime.datetime.strptime(text, layout).timestamp() * 1000)
        except ValueError:
            continue
    raise ValueError('The report has no usable scan time')


def _compliance_status(row):
    if row['status'] not in (FLAGGED, EXCEPTED):
        return 0
    return 3 if row['level'] in ('danger', 'warning') else 2


def _ocsf_cloud(row):
    cloud = {'provider': PROVIDER_NAMES.get(row['provider'], row['provider'])}
    if row['account_id']:
        cloud['account'] = {'uid': row['account_id']}
    if row['region']:
        cloud['region'] = row['region']
    return cloud


def _ocsf_event(row, run, time):
    event = {
        'activity_id': 1, 'category_uid': 2, 'class_uid': 2003, 'type_uid': 200301, 'time': time,
        'severity_id': {'danger': 4, 'warning': 3, 'review': 1}.get(row['level'], 0),
        'status_id': 3 if row['status'] == EXCEPTED else 1,
        'message': _message(row),
        'confidence_id': {'LOW': 1, 'MEDIUM': 2, 'HIGH': 3}.get(row['confidence'], 0),
        'compliance': {'status_id': _compliance_status(row), 'control': row['rule_id'],
                       'standards': row['controls'] or [
                           'Piarun Cloud Security ruleset ' + (text(run.get('ruleset_name')) or 'unknown')]},
        'finding_info': {'uid': _fingerprint(row), 'title': row['title'] or row['rule_id']},
        'metadata': {'version': '1.3.0', 'profiles': ['cloud'], 'product': {
            'name': 'Piarun Cloud Security', 'vendor_name': 'Piarun', 'version': str(run.get('version') or 'unknown')}},
        'cloud': _ocsf_cloud(row),
        'unmapped': {key: row[key] for key in ('status', 'service', 'resource_path', 'verification', 'reasons')}}
    name = row['resource_name'] or row['resource_id'] or row['resource_path']
    if name:
        event['resources'] = [{'name': name, **({'uid': row['resource_arn']} if row['resource_arn'] else {})}]
    if row['remediation']:
        event['remediation'] = {'desc': row['remediation'], 'references': row['references']}
    return event


def to_ocsf(rows, results):
    """Emit one OCSF 1.3.0 Compliance Finding with the cloud profile per line."""
    run = results.get('last_run') or {}
    time = _epoch_milliseconds(text(run.get('time'))) if rows else 0
    return ''.join(json.dumps(_ocsf_event(row, run, time), ensure_ascii=False) + '\n' for row in rows)


FORMATS = {'jsonl': to_jsonl, 'csv': to_csv, 'sarif': to_sarif, 'ocsf': to_ocsf}
