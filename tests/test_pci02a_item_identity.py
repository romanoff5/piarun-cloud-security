"""PCI-02A: comparison, exceptions and exports follow an element of a list, not its position (D-05)."""
import copy
import json
from types import SimpleNamespace

import pytest

from ScoutSuite.core.exceptions import RuleExceptions
from ScoutSuite.core.findings_report import FORMATS, compare_results, finding_rows
from ScoutSuite.core.item_identity import add_item_keys, counterpart, item_key


SSH, RDP, WEB = ({'port': port, 'cidr': '0.0.0.0/0'} for port in (22, 3389, 443))
GROUP = 'ec2.regions.eu-west-1.security_groups.sg-1'


def report(*grants, flagged=(22, 3389)):
    """A saved report in which a rule flags every grant that opens one of the given ports."""
    group = {'name': 'web', 'grants': list(copy.deepcopy(grants))}
    services = {'ec2': {'regions': {'eu-west-1': {'security_groups': {'sg-1': group}}}}}
    items = [f'{GROUP}.grants.{index}' for index, grant in enumerate(grants) if grant['port'] in flagged]
    finding = {'description': 'Open port', 'level': 'danger', 'items': items, 'flagged_items': len(items),
               'checked_items': len(grants)}
    add_item_keys(finding, services)
    services['ec2']['findings'] = {'open-port': finding}
    return {'provider_code': 'aws', 'account_id': '111111111111', 'services': services, 'last_run': {
        'time': '2026-01-01 00:00:00+0000'}, 'collection_status': {'issues': [], 'complete': True}}


def changes(before, after):
    counts = compare_results(before, after)['counts']
    return {change: count for change, count in counts.items() if count}


@pytest.mark.parametrize('after, expected', [
    ([RDP, SSH], {'unchanged': 2}), ([WEB, SSH, WEB, RDP], {'unchanged': 2}), ([RDP], {'unchanged': 1, 'resolved': 1}),
    ([RDP, SSH, SSH], {'unchanged': 2, 'new': 1}), ([WEB], {'resolved': 2})])
def test_comparison_follows_the_element(after, expected):
    assert changes(report(SSH, RDP), report(*after)) == expected
    assert changes(report(SSH, SSH), report(SSH)) == {'unchanged': 1, 'resolved': 1}


def test_the_reason_of_a_resolved_item():
    def reason(after):
        return [row['reason'] for row in compare_results(report(SSH), after)['items'] if row['change'] == 'resolved']

    assert reason(report(WEB, SSH, flagged=())) == ['no_longer_matches']
    assert reason(report(WEB)) == ['resource_or_setting_removed']


def test_reports_without_stored_keys_are_compared_alike():
    before = report(SSH, RDP)
    del before['services']['ec2']['findings']['open-port']['item_keys']
    assert changes(before, report(RDP, SSH)) == {'unchanged': 2}


def apply(entries, results):
    exceptions = RuleExceptions.__new__(RuleExceptions)
    exceptions.exceptions = {'ec2': {'open-port': entries}}
    exceptions.process(SimpleNamespace(services=results['services']))
    return results['services']['ec2']['findings']['open-port']


def entry(results, index):
    """What the viewer stores for one item: its path, and the path with the key."""
    finding = results['services']['ec2']['findings']['open-port']
    return [finding['items'][index], finding['items'][index] + ' ' + finding['item_keys'][index]]


def test_an_exception_hides_the_same_element_only():
    entries = entry(report(SSH, RDP), 0)
    results = report(RDP, SSH)
    finding = apply(entries, results)
    assert (finding['items'], finding['excepted_items']) == ([f'{GROUP}.grants.0'], [f'{GROUP}.grants.1'])
    assert finding['flagged_items'] == len(finding['item_keys']) == 1 and 'uncertain_exceptions' not in finding
    assert changes(report(SSH, RDP), results) == {'unchanged': 1, 'now_excepted': 1}


def test_an_exception_does_not_move_to_another_element():
    finding = apply(entry(report(SSH), 0), report(RDP))
    assert finding['items'] == [f'{GROUP}.grants.0'] and finding['excepted_items'] == []


def test_two_exceptions_for_one_position():
    finding = apply(entry(report(SSH), 0) + entry(report(RDP), 0), report(SSH, RDP))
    assert finding['items'] == [] and len(finding['excepted_items']) == 2


def test_an_old_exception_works_and_is_marked():
    finding = apply([f'{GROUP}.grants.0'], report(SSH, RDP))
    assert finding['excepted_items'] == finding['uncertain_exceptions'] == [f'{GROUP}.grants.0']


def test_fingerprints_and_rows():
    def sarif(results):
        rows = finding_rows(results)
        return [item['partialFingerprints'] for item in json.loads(FORMATS['sarif'](rows, results))['runs'][0]['results']]

    first, second = sarif(report(SSH, RDP)), sarif(report(RDP, SSH))
    assert {row['scoutsuiteFinding/v1'] for row in first} == {row['scoutsuiteFinding/v1'] for row in second}
    assert [row['scoutsuiteFinding/v2'] for row in first] == [row['scoutsuiteFinding/v2'] for row in second][::-1]
    assert len({value for row in first for value in row.values()}) == 4


def test_only_positions_get_a_key():
    services = {'s3': {'buckets': {'a.b': {'name': 'a.b', 'tags': [{'id': 'x', 'v': 1}, {'id': 'y'}]}, 80: {'l': ['q']}}}}
    assert item_key(services, 's3.buckets.a.b.name') == item_key(services, 's3.nothing') == ''
    assert item_key(services, 's3.buckets.80.l.0').startswith('k1:')
    changed = copy.deepcopy(services)
    changed['s3']['buckets']['a.b']['tags'] = [{'id': 'y'}, {'id': 'x', 'v': 2}]
    assert item_key(services, 's3.buckets.a.b.tags.0.v') == item_key(changed, 's3.buckets.a.b.tags.1.v')
    assert counterpart(services, changed, 's3.buckets.a.b.tags.0.v') == 's3.buckets.a.b.tags.1.v'
    assert counterpart(services, {'s3': {'buckets': {'a.b': {'tags': []}}}}, 's3.buckets.a.b.tags.0') == 's3.buckets.a.b.tags'
