"""Every field of schema 1 reaches the model or is carried, and a changed finding does not keep old words."""
import pytest

from piarun.contracts import SchemaError, from_schema_1, to_schema_1
from piarun.model import CheckedItem, Evidence, FindingStatus, GapStatus, Level, Outcome, Place, Run
from tests.contract.mapping import model, report, rule_data, strict, there_and_back
from tests.contract.model_samples import gap, ref
from tests.contract.schema import schema_problems


def found(payload, rule, service='s3'):
    return next(one for one in model(payload).findings if (one.service, one.rule_id) == (service, rule))


def test_a_report_with_every_field_comes_back():
    assert schema_problems(report()) == []
    assert strict(there_and_back(report())) == strict(report())
    assert from_schema_1(report()).carried.corrections() == []


def test_what_the_model_says_about_a_report():
    results = model(report())
    assert (results.account, results.services) == (Place('aws', '111111111111', partition='aws'), ('ec2', 's3'))
    assert results.run == Run('2026-12-25 10:00:00+0000', '1', 'default')
    assert results.inventory.gaps == (gap(),) and not results.is_complete
    volume, = results.inventory.of_kind('ec2', ['volumes'])
    bucket = results.inventory.of_kind('s3', ['buckets'])[0]
    assert volume.ref == ref('vol-1', 'ec2', 'eu-west-1', 'volumes', ('vpcs', 'vpc-1'))
    assert volume.properties['encrypted'] is True
    assert (bucket.name, bucket.arn, bucket.tags) == ('b-1', 'arn:aws:s3:::b-1', {'team': 'a'})
    assert bucket.properties == {'id': 'b-1', 'grants': ({'to': 'all'},)}


def test_what_the_model_says_about_findings():
    evidence, excepted = found(report(), 'evidence'), found(report(), 'excepted')
    assert (evidence.level, evidence.status, evidence.lacks_data) == (Level.DANGER, FindingStatus.FLAGGED, True)
    assert evidence.numbers == (4, 1, 0, 1, 1, 1) and evidence.gaps == (gap(),)
    assert evidence.flagged == (CheckedItem(ref('b-1'), Outcome.INSECURE, Evidence({'name': 'b-1'}, 'p'), 'versioning'),)
    assert (evidence.text.title, evidence.text.rationale, evidence.text.remediation, evidence.text.references) == (
        'Synthetic rule', 'why', 'how', ('https://a',))
    assert excepted.numbers[:3] == (3, 1, 1) and not excepted.lacks_data
    assert (excepted.flagged[0].setting, excepted.flagged[0].key) == ('grants.0', 'k1:0123')
    undetermined = found(report(), 'undetermined')
    assert undetermined.with_outcome(Outcome.UNKNOWN) == (CheckedItem(ref('b-3'), Outcome.UNKNOWN),)
    assert undetermined.status is found(report(), 'judged').status is FindingStatus.INCOMPLETE


@pytest.mark.parametrize('path, value, seen', [
    (('provider_code',), 'gcp', lambda results: results.account.provider == 'gcp'),
    (('account_id',), '222222222222', lambda results: results.account.account == '222222222222'),
    (('partition',), 'aws-cn', lambda results: results.account.partition == 'aws-cn'),
    (('service_list',), ['s3'], lambda results: results.services == ('s3',)),
    (('last_run', 'time'), 'now', lambda results: results.run.time == 'now'),
    (('last_run', 'version'), '2', lambda results: results.run.version == '2'),
    (('last_run', 'ruleset_name'), 'own', lambda results: results.run.ruleset == 'own'),
    (('collection_status', 'issues', 0, 'scope'), 'assessment', lambda results: results.inventory.gaps_of('any')),
    (('collection_status', 'issues', 0, 'scope'), 'ec2', lambda results: results.inventory.gaps_of('ec2')),
    (('collection_status', 'issues', 0, 'region'), None, lambda results: results.inventory.gaps[0].place.region is None),
    (('collection_status', 'issues', 0, 'status'), 'new',
     lambda results: results.inventory.gaps[0].status is GapStatus.PARTIAL),
    (('collection_status', 'issues', 0, 'reason_code'), 'X', lambda results: results.inventory.gaps[0].reason == 'X'),
    (('collection_status', 'issues', 0, 'operation'), 'O', lambda results: results.inventory.gaps[0].operation == 'O')])
def test_known_fields_reach_the_model(path, value, seen):
    payload = report()
    node = payload
    for part in path[:-1]:
        node = node[part]
    node[path[-1]] = value
    assert seen(model(payload)) and not seen(model(report()))
    assert strict(there_and_back(payload)) == strict(payload)


@pytest.mark.parametrize('status', ['partial', 'success'])
@pytest.mark.parametrize('complete', [True, False])
def test_a_report_that_calls_itself_incomplete_stays_so(status, complete):
    payload = report()
    payload['services']['s3']['findings'] = {}
    payload['collection_status'].update(issues=[], status=status, complete=complete)
    assert model(payload).is_complete == (complete and status == 'success')
    assert strict(there_and_back(payload)) == strict(payload)


@pytest.mark.parametrize('with_gap', [True, False])
def test_nothing_flagged_but_missing_data_is_incomplete_in_both_directions(with_gap):
    payload = report()
    payload['collection_status']['issues'] *= with_gap
    for rule in ('undetermined', 'judged'):
        assert found(payload, rule).status is FindingStatus.INCOMPLETE
        for after in (there_and_back(payload), to_schema_1(model(payload))):
            assert rule_data(after, rule)['assessment_status'] == 'incomplete'
            assert found(after, rule).status is FindingStatus.INCOMPLETE


@pytest.mark.parametrize('claim', [None, 'not_applicable', 'review'])
def test_a_report_cannot_talk_the_model_into_a_pass(claim):
    """The service has a gap, or an item is undetermined, and the finding does not mention it."""
    for rule in ('undetermined', 'judged'):
        payload = report()
        rule_data(payload, rule)['assessment_status'] = claim
        assert found(payload, rule).status is FindingStatus.INCOMPLETE
        assert strict(there_and_back(payload)) == strict(payload)


def add_everywhere(node, path=()):
    """Unknown fields in every object. Members of "services" and "findings" are objects with a meaning of their own."""
    if isinstance(node, dict):
        for name, child in list(node.items()):
            add_everywhere(child, (*path, name))
        if path[-1:] not in (('services',), ('findings',)):
            node['x-new'] = {'level': len(path), 'list': [1, None, {'deep': 1.0}]}
    elif isinstance(node, list):
        for child in node:
            add_everywhere(child, (*path, '[]'))


def test_unknown_fields_on_every_level_survive():
    payload = report()
    add_everywhere(payload)
    payload['services']['ec2']['findings'] = None
    payload['services']['later'] = None
    assert strict(payload).count('x-new') > 30
    assert strict(there_and_back(payload)) == strict(payload)
    assert found(payload, 'evidence').numbers == found(report(), 'evidence').numbers


@pytest.mark.parametrize('version', [0, 2, '1', True, None])
def test_another_version_is_refused(version):
    with pytest.raises(SchemaError, match='report_schema_version'):
        from_schema_1({**report(), 'report_schema_version': version})
    with pytest.raises(SchemaError, match='schema 0'):
        from_schema_1({name: value for name, value in report().items() if name != 'report_schema_version'})
