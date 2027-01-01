"""Finding rows from saved results, with the established export schema."""
from pathlib import Path

from piarun.contracts.item_identity import item_key, steps
from piarun.contracts.payload import read_bare_payload


ROW_SCHEMA = 'scoutsuite-finding-row-v1'
COLUMNS = (
    'status', 'level', 'provider', 'account_id', 'service', 'region', 'rule_id', 'title', 'resource_name',
    'resource_id', 'resource_arn', 'resource_path', 'confidence', 'verification', 'evidence', 'reasons',
    'remediation', 'references', 'controls', 'scan_time')
FLAGGED, UNKNOWN, EXCEPTED, NOT_ASSESSED = 'flagged', 'unknown', 'excepted', 'not_assessed'


def load_results(path):
    """Load a schema 0 or 1 results file, including bare JSON."""
    payload = read_bare_payload(Path(path))
    if not isinstance(payload.get('services'), dict) or not isinstance(payload.get('provider_code'), str):
        raise ValueError('Not a results file of this scanner')
    return payload


def _identity(services, path):
    result = dict.fromkeys(('resource_name', 'resource_id', 'resource_arn'), '')
    for prefix, node, _ in steps(services, path):
        if not isinstance(node, dict) or prefix.count('.') < 2:
            continue
        if any(text(node.get(field)) for field in ('name', 'arn')):
            result = {'resource_' + field: text(node.get(field)) for field in ('name', 'id', 'arn')}
    return result


def region_of(path):
    parts = path.split('.')
    return parts[2] if len(parts) > 2 and parts[1] == 'regions' else ''


def text(value):
    return value if isinstance(value, str) else ''


def closest(path, known):
    """Find a recorded path or its nearest recorded ancestor."""
    while path:
        if path in known:
            return path
        path = path.rpartition('.')[0]
    return None


def _as_object(value):
    return value if isinstance(value, dict) else {}


def _indexed(items):
    return {entry['resource_path']: entry for entry in items or []
            if isinstance(entry, dict) and isinstance(entry.get('resource_path'), str)}


class _FindingRows:
    def __init__(self, results, service, rule, finding):
        self.results, self.service, self.rule, self.finding = results, service, rule, finding
        self.observations = _indexed(_as_object(finding.get('evaluation_summary')).get('observations'))
        self.cards = _indexed(finding.get('finding_cards'))
        self.overall = _as_object(finding.get('confidence_assessment'))
        self.references = [value for value in finding.get('references') or [] if isinstance(value, str)]
        self.controls = [f"{row.get('benchmark_id')} {row.get('benchmark_version')} {row.get('control_id')}"
                         for row in finding.get('standard_mappings') or [] if isinstance(row, dict)]

    def _row(self, status, path):
        source = closest(path, self.observations)
        observation = self.observations.get(source, {})
        card = self.cards.get(source) or {}
        identity = _identity(self.results['services'], path)
        for key, value in (observation.get('resource_identity') or {}).items():
            if key in identity and text(value):
                identity[key] = value
        return {
            'status': status, 'level': text(self.finding.get('level')), 'provider': self.results['provider_code'],
            'account_id': str(self.results.get('account_id') or ''), 'service': self.service, 'region': region_of(path),
            'rule_id': self.rule, 'title': text(self.finding.get('description')), **identity, 'resource_path': path,
            'resource_key': item_key(self.results['services'], path),
            'confidence': text(card.get('confidence') or self.overall.get('confidence')),
            'verification': text(card.get('verification_status') or self.overall.get('verification_status')),
            'evidence': text(observation.get('outcome')),
            'reasons': list(card.get('reason_codes') or self.overall.get('reason_codes') or []),
            'remediation': text(self.finding.get('remediation')), 'references': self.references, 'controls': self.controls,
            'scan_time': text((self.results.get('last_run') or {}).get('time')),
        }

    def rows(self):
        flagged = [item for item in self.finding.get('items') or [] if isinstance(item, str)]
        explained = {closest(item, self.observations) for item in flagged}
        unknown = [path for path, observed in self.observations.items()
                   if path not in explained and observed.get('outcome') == 'unknown']
        for status, paths in ((FLAGGED, flagged), (EXCEPTED, self.finding.get('excepted_items') or []), (UNKNOWN, unknown)):
            yield from (self._row(status, path) for path in paths if isinstance(path, str))
        if self.finding.get('assessment_status') == 'incomplete' and not unknown:
            yield self._row(NOT_ASSESSED, '')


def finding_rows(results):
    """Every finding row of a report, in a stable order."""
    rows = []
    for service, data in results['services'].items():
        findings = _as_object(_as_object(data).get('findings'))
        for rule, finding in findings.items():
            if isinstance(finding, dict):
                rows.extend(_FindingRows(results, service, rule, finding).rows())
    return sorted(rows, key=lambda row: (row['service'], row['rule_id'], row['resource_path'], row['status']))
