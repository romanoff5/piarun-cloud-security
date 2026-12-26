"""Who may do what: the tree of permissions, and the policies of each identity, as IAM delivers them after a scan."""
import json

import pytest

from tests.contract.accounts.iam_api import arn, document, one_statement, unique_id
from tests.contract.aws_errors import denied
from tests.contract.iam_collection import LAMBDA, by_name, collect

ANNA, STAFF, JOB = unique_id('U', 'anna'), unique_id('G', 'staff'), unique_id('R', 'job')
POLICY = unique_id('ANPA', 'reader')
BUCKET = 'arn:aws:s3:::reports/*'
CONDITION = {'Bool': {'aws:MultiFactorAuthPresent': 'true'}}


def permissions(tree, path=()):
    """Every leaf: (Action or NotAction, action, kind, effect, identity, Resource or NotResource, resource, source, policy)."""
    if set(tree) == {'condition'}:
        return {path: tree['condition']}
    return {place: value for name, branch in tree.items() for place, value in permissions(branch, (*path, name)).items()}


def attached(**kinds):
    return {f'Policy{kind}s': [{f'{kind}Name': name, f'{kind}Id': unique_id('X', name + 'x')}
                               for name in kinds.get(kind.lower() + 's', ())] for kind in ('User', 'Group', 'Role')}


def test_inline_policies_of_every_kind():
    inline = {'inline': {'read': document({'Condition': CONDITION})}}
    service, gaps, _ = collect(
        users={'anna': inline}, groups={'staff': inline}, roles={'job': {'trust': LAMBDA, **inline}}, finalize=True)
    policy, = service['users'][ANNA]['inline_policies']
    assert gaps == [] and permissions(service['permissions']) == {
        ('Action', 's3:GetObject', kind, 'Allow', identity, 'Resource', BUCKET, 'inline_policies', policy): CONDITION
        for kind, identity in (('users', ANNA), ('groups', STAFF), ('roles', JOB))}


@pytest.mark.parametrize('statement, expected', [
    ({'Action': ['a:B', 'a:C'], 'Resource': ['x', 'y']},
     {('Action', action, 'Resource', resource) for action in ('a:B', 'a:C') for resource in 'xy'}),
    ({'NotAction': 'iam:*', 'Resource': '*'}, {('NotAction', 'iam:*', 'Resource', '*')}),
    ({'Effect': 'Allow', 'Action': 's3:*', 'NotResource': 'x'}, {('Action', 's3:*', 'NotResource', 'x')})],
    ids=['lists', 'NotAction', 'NotResource'])
@pytest.mark.parametrize('form', [document, one_statement])
def test_every_form_of_a_statement(form, statement, expected):
    service, _, _ = collect(users={'anna': {'inline': {'p': form(dict(statement))}}}, finalize=True)
    found = permissions(service['permissions'])
    assert {(place[0], place[1], place[5], place[6]) for place in found} == expected and set(found.values()) == {None}
    kept, = service['users'][ANNA]['inline_policies'].values()  # The report shows lists, whatever AWS returned.
    assert all(isinstance(value, list) for name, value in kept['PolicyDocument']['Statement'][0].items() if name != 'Effect')


def test_a_managed_policy_is_joined_with_its_identities():
    service, gaps, _ = collect(
        users={'anna': {}}, groups={'staff': {}}, roles={'job': {'trust': LAMBDA}, 'idle': {'trust': LAMBDA}},
        policies={'reader': {'document': document({})}}, finalize=True,
        answers={'ListEntitiesForPolicy': attached(users=['anna'], groups=['staff'], roles=['job'])})
    assert gaps == [] and service['policies'][POLICY]['attached_to'] == {
        'users': [{'name': 'anna', 'id': ANNA}], 'groups': [{'name': 'staff', 'id': STAFF}],
        'roles': [{'name': 'job', 'id': JOB}]}
    for kind, name in (('users', 'anna'), ('groups', 'staff'), ('roles', 'job')):
        identity = by_name(service[kind])[name]
        assert (identity['policies'], identity['policies_counts']) == ([POLICY], 1)
    assert 'policies' not in by_name(service['roles'])['idle']
    assert set(permissions(service['permissions'])) == {
        ('Action', 's3:GetObject', kind, 'Allow', identity, 'Resource', BUCKET, 'policies', POLICY)
        for kind, identity in (('users', ANNA), ('groups', STAFF), ('roles', JOB))}


def test_an_identity_that_was_not_listed_has_no_id():
    service, _, _ = collect(policies={'reader': {'document': document({})}}, finalize=True,
                            answers={'ListEntitiesForPolicy': attached(roles=['job'])})
    assert service['policies'][POLICY]['attached_to'] == {'roles': [{'name': 'job', 'id': None}]}
    assert permissions(service['permissions']) == {}


@pytest.mark.parametrize('entities, left', [(attached(), {}), (denied(), None)], ids=['attached to nothing', 'refused'])
def test_a_policy_without_known_identities_gives_no_permission(entities, left):
    service, _, _ = collect(policies={'reader': {'document': one_statement({})}}, finalize=True,
                            answers={'ListEntitiesForPolicy': entities})
    policy = service['policies'][POLICY]
    assert policy['attached_to'] == left and service['permissions'] == {'Action': {}}
    assert policy['PolicyDocument']['Statement'] == [{'Effect': 'Allow', 'Action': ['s3:GetObject'], 'Resource': [BUCKET]}]


def test_the_relationships_are_made_after_the_policies_are_joined():
    pass_role = document({'Action': 'iam:PassRole', 'Resource': arn('role', '*')})
    service, _, _ = collect(roles={'job': {'trust': LAMBDA, 'inline': {'p': pass_role}}}, finalize=True)
    assert service['identity_inventory']['status'] == 'complete' and service['relationship_graph']['status'] == 'complete'
    assert json.dumps(service['relationship_graph'], default=str).count(arn('role', 'job')) >= 1
