"""Compare saved findings with the coverage of each scan."""
from collections import Counter
from types import MappingProxyType

from piarun.contracts.item_identity import counterpart, steps
from piarun.report.findings import EXCEPTED, FLAGGED, closest, finding_rows, region_of, text
from piarun.report.run_differences import warnings_about


COMPARISON_SCHEMA = 'scoutsuite-findings-comparison-v1'
NEW, RESOLVED, CHANGED, UNCHANGED = 'new', 'resolved', 'changed', 'unchanged'
NOW_EXCEPTED, NOT_ASSESSABLE, FIRST_ASSESSED = 'now_excepted', 'no_longer_assessable', 'first_assessed'
CHANGES = (NEW, FIRST_ASSESSED, CHANGED, NOT_ASSESSABLE, NOW_EXCEPTED, RESOLVED, UNCHANGED)
SHARED_COLLECTION = {'vpc': ('ec2',)}
RULE_EVALUATION_REASON_CODES = frozenset({'RuleEvidenceUnknown', 'RuleEvaluation'})
# Scope names written by historical AWS reports, before offline reporting had its own boundary.
AWS_SCOPE_ALIASES = MappingProxyType({
    'apigatewayv2': 'apigateway', 'lambda': 'awslambda', 'resourcegroupstaggingapi': 'backup',
    'bedrock-agent': 'bedrock', 'logs': 'cloudwatch', 'cognito-idp': 'cognito', 'cognito-identity': 'cognito',
    'elasticloadbalancing': 'elbv2', 'events': 'eventbridge', 'identitystore': 'identitycenter',
    'sso-admin': 'identitycenter', 'macie2': 'macie', 'kafka': 'msk', 'network-firewall': 'networkfirewall',
    'account': 'organizations', 'route53domains': 'route53', 's3control': 's3', 'secrets manager': 'secretsmanager',
    'systems manager': 'ssm',
})


class _Coverage:
    """Whether a report assessed an item that its rule did not flag."""

    def __init__(self, results, aliases):
        self.services = results['services']
        status = results.get('collection_status')
        self.known = isinstance(status, dict)
        self.gaps = {}
        self._evidence = {}
        if self.known:
            for issue in status.get('issues') or []:
                if issue.get('reason_code') not in RULE_EVALUATION_REASON_CODES:
                    scope = aliases.get(issue.get('scope'), issue.get('scope'))
                    self.gaps.setdefault(scope, set()).add(issue.get('region') or 'global')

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

    def _has_gap(self, service, region):
        for scope in (service, 'assessment', *SHARED_COLLECTION.get(service, ())):
            regions = self.gaps.get(scope, ())
            if regions and (not region or 'global' in regions or region in regions):
                return True
        return False

    def missing(self, service, rule, path):
        finding = self._finding(service, rule)
        if finding is None:
            return 'rule_not_evaluated'
        region = region_of(path)
        if region and region not in (self.services[service].get('regions') or {}):
            return 'region_not_scanned'
        evidence = self._paths(service, rule, finding)
        source = closest(path, evidence)
        if source:
            return 'evidence_unknown' if evidence[source] == 'unknown' else 'evidence_still_insecure'
        if not self.known:
            return 'collection_status_missing'
        if self._has_gap(service, region):
            return 'collection_incomplete'
        if finding.get('assessment_status') == 'incomplete' and 'unknown' not in evidence.values():
            return 'rule_incomplete'
        return ''


def _by_status(results):
    rows = {FLAGGED: {}, EXCEPTED: {}}
    seen = Counter()
    for row in finding_rows(results):
        status = row['status']
        if status in rows:
            item = (row['service'], row['rule_id'], row['resource_key'] or row['resource_path'])
            rows[status][(*item, seen[status, item])] = row
            seen[status, item] += 1
    return rows


def _matched(first, second):
    changes = {name: [first[name], second[name]] for name in ('level', 'confidence', 'verification')
               if first[name] != second[name]}
    return CHANGED if changes else UNCHANGED, '', changes


def _removed(earlier, later, row):
    original = row['resource_path']
    path = counterpart(earlier.services, later.services, original)
    reason = later.missing(row['service'], row['rule_id'], path)
    if reason:
        return NOT_ASSESSABLE, reason, {}
    old_depth = sum(1 for _ in steps(earlier.services, original))
    new_depth = sum(1 for _ in steps(later.services, path))
    return RESOLVED, 'no_longer_matches' if new_depth >= old_depth else 'resource_or_setting_removed', {}


def _classify(earlier, later, first, second, excepted):
    if first and second:
        return _matched(first, second)
    if second:
        path = counterpart(later.services, earlier.services, second['resource_path'])
        reason = earlier.missing(second['service'], second['rule_id'], path)
        return FIRST_ASSESSED if reason else NEW, reason, {}
    if excepted:
        return NOW_EXCEPTED, '', {}
    return _removed(earlier, later, first)


def _changes(before, after, aliases):
    earlier = _Coverage(before, aliases)
    later = _Coverage(after, aliases)
    old = _by_status(before)[FLAGGED]
    subsequent = _by_status(after)
    new, excepted = subsequent[FLAGGED], subsequent[EXCEPTED]
    latest = {**old, **new}
    for key in sorted(latest, key=lambda match: (*match[:2], latest[match]['resource_path'], match[3])):
        first, second = old.get(key), new.get(key)
        change, reason, changes = _classify(earlier, later, first, second, key in excepted)
        yield {'change': change, 'reason': reason, 'changes': changes, **(second or first)}


def compare_results(before, after, *, scope_aliases=AWS_SCOPE_ALIASES):
    """Classify flagged items from two reports of the same account."""
    for key in ('provider_code', 'account_id'):
        if not before.get(key) or before.get(key) != after.get(key):
            raise ValueError(f'The reports have a different or missing {key}')
    aliases = scope_aliases if before['provider_code'] == 'aws' else {}
    rows = list(_changes(before, after, aliases))
    counts = Counter(row['change'] for row in rows)
    runs = [results.get('last_run') or {} for results in (before, after)]
    return {'schema': COMPARISON_SCHEMA, 'provider': after['provider_code'], 'account_id': str(after['account_id']),
            'before': text(runs[0].get('time')), 'after': text(runs[1].get('time')), 'warnings': warnings_about(before, after),
            'counts': {change: counts[change] for change in CHANGES}, 'items': rows}
