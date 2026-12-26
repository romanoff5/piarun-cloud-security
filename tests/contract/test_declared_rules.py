"""Rules from files: every case of the document, how an object is found, and that nothing missing or strange looks clean."""
import pytest

from piarun.model import FindingStatus, Marker, Outcome, Place
from piarun.rules import operators
from tests.contract.declared import evaluate, in_short, inventory_of, paths, ruleset_of
from tests.contract.model_samples import gap
from tests.contract.rule_file_cases import RULE_FILE_CASES, SERVICES


S, I, U = Outcome.SECURE, Outcome.INSECURE, Outcome.UNKNOWN


@pytest.mark.parametrize('case', RULE_FILE_CASES, ids=lambda case: case.name)
def test_every_case_of_the_document(case, tmp_path):
    found = evaluate(ruleset_of(tmp_path, case.rule, case.entries), inventory_of(SERVICES))
    assert set(found) == set(case.findings)
    for rule_id, expected in case.findings.items():
        assert {name: in_short(found[rule_id])[name] for name in expected} == expected


def outcomes(folder, conditions, services, *gaps, path='svc.things.id', **rule):
    """{outcome: item paths} of one rule."""
    ruleset = ruleset_of(folder, {'path': path, 'conditions': conditions, **rule})
    assert ruleset.problems == ()
    found, = evaluate(ruleset, inventory_of(services, *gaps)).values()
    return {outcome: names for outcome in Outcome if (names := paths(found, outcome))}, found


def in_things(**things):
    return {'svc': {'things': things}}


G1 = {'name': 'g', 'arn': 'arn:g', 'open': True, 'rules': [{'port': 22}, {'port': 80}]}
NAMED = {'svc': {'regions': {'r': {'groups': {'g.1': G1}}}}}


def test_an_item_belongs_to_the_closest_resource(tmp_path):
    found, finding = outcomes(tmp_path, [['svc.regions.id.groups.id.rules.id.port', 'equal', '22']][0], NAMED,
                              path='svc.regions.id.groups.id.rules.id')
    assert found == {I: ['svc.regions.r.groups.g.1.rules.0'], S: ['svc.regions.r.groups.g.1.rules.1']}
    item, = finding.flagged
    assert (item.resource.id, item.resource.place.region, item.setting) == ('g.1', 'r', 'rules.0')
    assert item.evidence.values == {'rules.0.port': 22} and item.evidence.source == 'svc.regions.id.groups.id.rules.id'


@pytest.mark.parametrize('path, region, setting', [('svc.regions.id', 'r', ''), ('svc.regions.id.default', 'r', 'default'),
                                                   ('svc.policy.length', 'global', 'policy.length'), ('svc', 'global', '')])
def test_a_setting_belongs_to_its_region_or_account(tmp_path, path, region, setting):
    services = {'svc': {'policy': {'length': 8}, 'regions': {'r': {'id': 'r', 'default': False}}}}
    _, finding = outcomes(tmp_path, [], services, path=path)
    item, = finding.items
    assert (type(item.resource), item.resource.service, item.resource.region, item.setting) == (Place, 'svc', region, setting)


@pytest.mark.parametrize('condition, outcome', [
    (['svc.racks.id.units.id', 'equal', 'one'], I), (['svc.racks.id.units.id', 'containAtLeastOneOf', ['one']], I),
    (['this', 'match', 'on.'], I), (['svc.racks.id', 'notEqual', 'left'], S),
    (['svc.racks.id.units.id.', 'withKey', 'size'], I),
    (['svc.racks.id.units.id', 'withKey', 'size'], I), (['svc.racks.id.units.id.', 'equal', "{'size': 1}"], I),
    (['svc.names._GET_VALUE_AT_(svc.racks.id)', 'equal', 'L'], I), (['svc.names.right', 'equal', 'L'], S),
    (['svc.names._GET_VALUE_AT_(svc.next._GET_VALUE_AT_(svc.racks.id))', 'equal', 'R'], I),
    (['size', 'equal', '_GET_VALUE_AT_(svc.none)'], U), (['size', 'notEqual', '_GET_VALUE_AT_(svc.none)'], U),
    (['size', 'equal', '_GET_VALUE_AT_(svc.nested.deep.0)'], I), (['svc.nested.deep.7', 'equal', '1'], U),
    (['svc.racks.id.units.id.size.more', 'null', ''], I), (['svc.names.id', 'equal', 'L'], U)])
def test_what_a_path_of_a_condition_means(tmp_path, condition, outcome):
    """An object at the end of a path is meant by its name, unless a dot follows or the operator looks into objects."""
    services = {'svc': {'racks': {'left': {'units': {'one': {'size': 1}}}}, 'names': {'left': 'L', 'right': 'R'},
                        'next': {'left': 'right'}, 'nested': {'deep': [1, 2]}}}
    found, _ = outcomes(tmp_path, condition, services, path='svc.racks.id.units.id')
    assert set(found) == {outcome}


def test_absent_things_elsewhere_are_unknown_if_a_gap_can_hide_them(tmp_path):
    condition, services = ['other.regions.r.default', 'null', ''], {**in_things(a={'x': 1}), 'other': {'x': 1}}
    for number, (region, expected) in enumerate(((None, U), ('r', U), ('q', I))):
        found, _ = outcomes(tmp_path / str(number), condition, services, gap('other', region))
        assert set(found) == {expected}
    assert set(outcomes(tmp_path / 'none', condition, services)[0]) == {I}
    assert set(outcomes(tmp_path / 'own', ['x', 'notNull', ''], services, gap('svc', None))[0]) == {I}
    assert set(outcomes(tmp_path / 'absent', ['other.regions.r.default', 'null', ''], in_things(a={}), gap('other'))[0]) == {I}


@pytest.mark.parametrize('services, status', [
    ({}, 'incomplete'), ({'svc': {}}, 'incomplete'), ({'svc': {'things': {}}}, 'not_applicable'),
    ({'svc': {'things': []}}, 'not_applicable'), ({'svc': {'things': None}}, 'incomplete'),
    ({'svc': {'things': 'text'}}, 'incomplete'), (in_things(a={'on': None}), 'incomplete'),
    (in_things(a={'on': 7}), 'incomplete'),
    (in_things(a=None), 'incomplete'), (in_things(a='text'), 'incomplete'), (in_things(a={'on': True}), 'secure')])
def test_what_was_not_collected_is_never_clean(tmp_path, services, status):
    _, finding = outcomes(tmp_path, ['svc.things.id.on', 'false', ''], services)
    assert finding.status is FindingStatus(status)


@pytest.mark.parametrize('part', ['regions', 'subscriptions', 'projects'])
def test_an_account_without_any_part_was_not_read(tmp_path, part):
    _, finding = outcomes(tmp_path, [], {'svc': {part: {}}}, path=f'svc.{part}.id.things.id')
    assert (finding.status, finding.gaps[0].reason) == (FindingStatus.INCOMPLETE, 'RulePathNotCollected')


def test_a_strange_value_on_the_way_is_an_unknown_item(tmp_path):
    services = in_things(a={'grants': 'text', 'name': 'a'}, b={'grants': [{'on': True}]}, c={'other': 1}, d={'grants': []})
    found, finding = outcomes(tmp_path, ['svc.things.id.grants.id.on', 'false', ''], services, path='svc.things.id.grants.id')
    assert found == {U: ['svc.things.a.grants'], S: ['svc.things.b.grants.0']}
    unknown, = finding.with_outcome(U)
    assert unknown.evidence.values == {'grants': Marker.PRESENT, 'why unknown': 'a value where the path has an object'}


def test_a_list_where_the_path_has_a_name(tmp_path):
    found, _ = outcomes(tmp_path, [], in_things(a={'policy': [{'Statement': []}]}), path='svc.things.id.policy.Statement.id')
    assert found == {U: ['svc.things.a.policy']}


def test_one_object_where_a_list_is_expected_is_not_clean(tmp_path):
    """X-32: Statement can be one object. Its entries are then the items, and nobody can judge them."""
    services = in_things(a={'policy': {'Statement': {'Effect': 'Allow', 'Action': '*'}}})
    found, _ = outcomes(tmp_path, ['svc.things.id.policy.Statement.id.Effect', 'equal', 'Allow'], services,
                        path='svc.things.id.policy.Statement.id')
    assert set(found) == {U}


@pytest.mark.parametrize('rule, item', [
    ({'id_suffix': 'on'}, 'svc.things.a.on'), ({'class_suffix': 'on'}, 'svc.things.a.on'),
    ({'id_suffix': 'x', 'class_suffix': 'on'}, 'svc.things.a.x'),
    ({'id_suffix': '_GET_VALUE_AT_(svc.things.id.n).z'}, 'svc.things.a.7.z'),
    ({'id_suffix': '_GET_VALUE_AT_(svc.things.id.none)'}, 'svc.things.a')])
def test_the_setting_that_a_report_marks(tmp_path, rule, item):
    found, _ = outcomes(tmp_path, ['on', 'false', ''], in_things(a={'on': False, 'n': 7}, b={'on': True}, c={}), **rule)
    assert found == {I: [item], S: ['svc.things.b'], U: ['svc.things.c']}


def test_an_error_concerns_one_item(tmp_path, monkeypatch):
    monkeypatch.setitem(operators.ABOUT_ABSENCE, 'equal', lambda value, _: 1 // value)
    found, finding = outcomes(tmp_path, ['size', 'equal', 'x'], in_things(a={'size': 1}, b={'size': 0}))
    assert found == {I: ['svc.things.a'], U: ['svc.things.b']}
    assert finding.with_outcome(U)[0].evidence.values['why unknown'] == 'ZeroDivisionError'


def test_the_evidence_says_what_was_seen(tmp_path):
    conditions = ['and', ['svc.things.id.', 'withKey', 'on'], ['on', 'false', ''], ['svc.mode', 'equal', 'x']]
    _, finding = outcomes(tmp_path, conditions,
                          {'svc': {'things': {'a': {'name': 'a', 'on': False, 'big': [1] * 50}}}})
    item, = finding.items
    assert item.evidence.values == {
        'this': ('on', 'big', 'name'), 'on': False, 'svc.mode': Marker.ABSENT, 'why unknown': 'no value'}
