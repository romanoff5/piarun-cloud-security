"""Two reports are compared by meaning: order says nothing, and a lost warning always counts."""
import copy

import pytest

from tests.contract.canonical import canonical
from tests.contract.comparison import ADDED, CHANGED, FALSE_CLEAN, LOST, LOWER_LEVEL, compare, never_acceptable, unexplained


GROUP = 'ec2.regions.eu-west-1.vpcs.vpc-1.security_groups.sg-1'
RULE = ('ec2', 'open-port')


def report():
    """A small hand-written report: one group with two open ports, of which the rule names the first."""
    group = {'name': 'web', 'arn': 'arn:aws:ec2:eu-west-1:111111111111:security-group/sg-1',
             'grants': [{'port': 22, 'cidr': '0.0.0.0/0'}, {'port': 443, 'cidr': '0.0.0.0/0'}]}
    finding = {'level': 'danger', 'items': [GROUP + '.grants.0'], 'flagged_items': 1, 'checked_items': 2}
    return {'account_id': '111111111111', 'collection_status': {'issues': []}, 'services': {'ec2': {
        'regions': {'eu-west-1': {'vpcs': {'vpc-1': {'security_groups': {'sg-1': group}}}}},
        'findings': {'open-port': finding}}}}


def group_of(results):
    return results['services']['ec2']['regions']['eu-west-1']['vpcs']['vpc-1']['security_groups']


def finding_of(results):
    return results['services']['ec2']['findings']['open-port']


def reorder(results):
    group_of(results)['sg-1']['grants'].reverse()
    finding_of(results)['items'] = [GROUP + '.grants.1']


def test_an_item_is_named_by_content():
    (record, count), = canonical(report())['item'].items()
    assert record[-1] == 'grants.[{"cidr":"0.0.0.0/0","port":22}]' and count == 1


def test_another_order_is_no_difference():
    after = report()
    reorder(after)
    assert compare(report(), after) == []


@pytest.mark.parametrize('change, kinds', [
    (lambda results: group_of(results).clear(), {LOST, ADDED}),
    (lambda results: finding_of(results).update(level='warning'), {LOWER_LEVEL}),
    (lambda results: finding_of(results).update(items=[], flagged_items=0), {LOST, FALSE_CLEAN}),
    (lambda results: finding_of(results).update(items=[GROUP + '.grants.1']), {LOST, ADDED}),
    (lambda results: finding_of(results).update(checked_items=3), {CHANGED}),
    (lambda results: results['services']['ec2']['findings'].clear(), {LOST}),
    (lambda results: results['collection_status']['issues'].append(
        {'scope': 'ec2', 'status': 'denied', 'reason_code': 'AccessDenied'}), {ADDED}),
])
def test_a_change_of_meaning_is_a_difference(change, kinds):
    after = report()
    change(after)
    assert {difference.kind for difference in compare(report(), after)} == kinds


def test_unknown_must_not_become_passed():
    before, after = report(), report()
    finding_of(before).update(items=[], flagged_items=0, assessment_status='incomplete')
    finding_of(after).update(items=[], flagged_items=0)
    difference, = compare(before, after)
    assert difference.kind == FALSE_CLEAN and never_acceptable(difference)
    assert unexplained([difference], [(difference.record, 'approved', 'somebody said so')]) == [difference]


def test_an_approval_needs_a_verdict_and_a_reason():
    after = copy.deepcopy(report())
    finding_of(after).update(checked_items=3)
    differences = compare(report(), after)
    record = ('finding', *RULE)
    assert unexplained(differences, [(record, 'old defect', 'one grant was not counted')]) == []
    assert unexplained(differences, [(record, 'new defect', 'known')]) == differences
    assert unexplained(differences, [(record, 'approved', '')]) == differences
