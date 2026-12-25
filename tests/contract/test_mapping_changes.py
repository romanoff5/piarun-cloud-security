"""Writing results that were not read like this: a changed finding, another inventory, and a new scan."""
import copy
import dataclasses

import pytest

from piarun.contracts import from_schema_1, to_schema_1
from piarun.model import (
    CheckedItem, Evidence, Inventory, Marker, Outcome, Resource, Results, Run, Secret)
from tests.contract.mapping import BUCKETS, model, report, rule_data, strict
from tests.contract.model_samples import ACCOUNT, NOW, finding, gap, item, place, ref
from tests.contract.schema import schema_problems


def test_a_changed_finding_keeps_its_texts_and_not_its_old_evidence():
    payload = report()
    rule_data(payload, 'evidence').update(new_field='kept', finding_cards=[{'old': 1}])
    saved = from_schema_1(payload)
    findings = {one.rule_id: one for one in saved.results.findings}
    accepted = dataclasses.replace(findings['evidence'], items=(), excepted=findings['evidence'].flagged)
    changed = dataclasses.replace(saved.results, findings=(accepted, findings['excepted']))
    after = to_schema_1(changed, saved.carried)
    data = rule_data(after, 'evidence')
    assert (data['flagged_items'], data['items'], data['excepted_items']) == (0, [], [f'{BUCKETS}.b-1.versioning'])
    assert data['new_field'] == 'kept' and data['dashboard_name'] == 'Buckets' and 'finding_cards' not in data
    assert data['evaluation_summary']['counts'] == {'insecure': 1, 'unknown': 0, 'secure': 1, 'not_applicable': 1}
    assert set(after['services']['s3']['findings']) == {'evidence', 'excepted'}
    assert rule_data(after, 'excepted') == rule_data(payload, 'excepted') and after['metadata'] == {'view': 1}
    assert after['last_run']['summary']['s3']['flagged_items'] == 1 and schema_problems(after) == []


def test_carried_fields_do_not_follow_another_inventory():
    saved = from_schema_1(report())
    with pytest.raises(ValueError, match='another inventory'):
        to_schema_1(dataclasses.replace(saved.results, inventory=Inventory(gaps=(gap(),))), saved.carried)


def test_reading_and_writing_share_nothing_with_the_caller():
    payload = report()
    saved, before = from_schema_1(payload), strict(payload)
    first = to_schema_1(saved.results, saved.carried)
    for changed in (payload, first):
        changed['metadata']['view'] = 2
        rule_data(changed, 'excepted')['uncertain_exceptions'].append('x')
    assert strict(to_schema_1(saved.results, saved.carried)) == before


def test_a_new_scan_becomes_a_valid_report():
    volume = Resource(ref('vol-1', 'ec2', 'eu-west-1', 'volumes', ('vpcs', 'vpc-1')), properties={
        'time': NOW, 'password': Secret('x').presence, 'key': Marker.ABSENT})
    whole = CheckedItem(place('ec2', 'eu-west-1'), Outcome.INSECURE, Evidence({'enabled': False}, 'ec2:Get'), 'encryption')
    results = Results(ACCOUNT, Run('t', '1', 'default'), ('ec2', 's3', 'sns'), Inventory((volume,)), (
        finding(Outcome.SECURE, Outcome.NOT_APPLICABLE, Outcome.UNKNOWN), dataclasses.replace(finding(
            service='ec2', rule='ec2-rule'), items=(whole,), excepted=(item(key='k1:1', service='ec2'),))))
    after = to_schema_1(copy.deepcopy(results))
    assert schema_problems(after) == [] and set(after['services']) == {'ec2', 's3', 'sns'}
    region = after['services']['ec2']['regions']['eu-west-1']
    assert region['vpcs']['vpc-1']['volumes'] == {'vol-1': {
        'id': 'vol-1', 'time': '2026-12-25 00:00:00+00:00', 'password': 'present', 'key': None}}
    assert [region[name] for name in ('id', 'name', 'region')] == ['eu-west-1'] * 3
    assert after['services']['ec2']['findings']['ec2-rule']['items'] == ['ec2.regions.eu-west-1.encryption']
    assert model(after).findings[1].numbers == results.findings[1].numbers == (3, 0, 0, 1, 1, 1)


@pytest.mark.parametrize('resources', [
    (Resource(ref('b'), properties={'parts': {'p': 1}}), Resource(ref('p', kind='parts', within=('buckets', 'b')), 'p')),
    (Resource(ref('b'), properties={'parts': 1}), Resource(ref('p', kind='parts', within=('buckets', 'b')), 'p'))])
def test_two_things_at_one_place_are_an_error(resources):
    with pytest.raises(ValueError, match='a property|the name of a collection'):
        to_schema_1(Results(ACCOUNT, Run('', '1', ''), ('s3',), Inventory(resources)))


def test_what_does_not_apply_never_becomes_secure():
    results = Results(ACCOUNT, Run('', '1', ''), ('s3',), findings=(finding(Outcome.SECURE, *[Outcome.NOT_APPLICABLE] * 2),))
    assert model(to_schema_1(results)).findings[0].numbers == results.findings[0].numbers == (3, 0, 0, 0, 1, 2)
