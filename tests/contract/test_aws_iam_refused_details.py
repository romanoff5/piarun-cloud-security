"""One refused detail does not cost a user, role or policy (X-45). What it leaves unknown does not pass a rule."""
import pytest

from tests.contract import adapter_current as scanner
from tests.contract.accounts import iam
from tests.contract.accounts.iam_api import arn, document, unique_id
from tests.contract.aws_account import NOW
from tests.contract.aws_errors import denied, error
from tests.contract.faults import with_fault
from tests.contract.iam_collection import LAMBDA, by_name, collect
from tests.contract.test_aws_iam_permissions import attached, permissions
from tests.contract.verdicts import verdict


@pytest.mark.parametrize('problem, status', [(denied(), 'denied'), (error('ThrottlingException'), 'failed')])
@pytest.mark.parametrize('kind, operation', [('users', 'ListUserTags'), ('roles', 'ListRoleTags')])
def test_refused_tags_keep_the_identity(kind, operation, problem, status):
    service, gaps, _ = collect(**{kind: {'job': {'trust': LAMBDA}}}, answers={operation: problem}, finalize=True)
    identity = by_name(service[kind])['job']
    assert identity['tags_collection_status'] == 'failed' and 'Tags' not in identity
    assert [gap[:2] for gap in gaps] == [(status, 'iam')]


@pytest.mark.parametrize('kind', ['users', 'roles'])
def test_tags_that_were_read_are_complete(kind):
    service, _, _ = collect(**{kind: {'job': {'trust': LAMBDA}}})
    assert by_name(service[kind])['job']['tags_collection_status'] == 'complete'


@pytest.mark.parametrize('problem, status', [(denied(), 'denied'), (error('ThrottlingException'), 'failed')])
def test_a_refused_document_keeps_the_policy(problem, status):
    service, gaps, _ = collect(roles={'job': {'trust': LAMBDA}}, policies={'reader': {'document': document({})}},
                               finalize=True, answers={
                                   'GetPolicyVersion': problem, 'ListEntitiesForPolicy': attached(roles=['job'])})
    policy, = service['policies'].values()
    assert policy['PolicyDocument'] is None and [role['name'] for role in policy['attached_to']['roles']] == ['job']
    assert by_name(service['roles'])['job']['policies'] == [policy['id']]  # Only what it allows is unknown.
    assert permissions(service['permissions']) == {} and [gap[:2] for gap in gaps] == [(status, 'iam')]


CONTENT = ['iam-managed-policy-allows-' + name for name in ('NotActions', 'full-privileges', 'iam-PassRole', 'sts-AssumeRole')]


@pytest.mark.parametrize('fault', ['denied', 'throttled'])
def test_rules_about_a_document_do_not_pass_without_it(tmp_path, fault):
    run = scanner.scan_aws(with_fault(iam.good(), 'iam:GetPolicyVersion', fault), iam.SERVICES, tmp_path, **iam.OPTIONS)
    assert run.exit_code == 200
    found = {rule: verdict(run.results(), rule) for rule in CONTENT}
    assert {rule: result.evidence for rule, result in found.items()} == dict.fromkeys(CONTENT, 'incomplete')
    assert all(any('reader' in names for names in result.unknown) for result in found.values())  # It names the policy.


@pytest.mark.parametrize('operation, rule, flagged', [
    ('iam:ListUserTags', 'iam-user-without-mfa', 'nomfa'),
    ('iam:ListRoleTags', 'iam-assume-role-policy-allows-all', 'anyone')])
def test_rules_judge_identities_without_their_tags(tmp_path, operation, rule, flagged):
    run = scanner.scan_aws(with_fault(iam.bad(), operation, 'denied'), iam.SERVICES, tmp_path, **iam.OPTIONS)
    result = verdict(run.results(), rule)
    assert result.evidence == 'evaluated' and any(flagged in names for names in result.flagged)


def test_a_role_without_a_trust_policy_is_incomplete():
    listing = {'IsTruncated': False, 'Roles': [{
        'RoleName': 'job', 'RoleId': unique_id('R', 'job'), 'Arn': arn('role', 'job'), 'Path': '/', 'CreateDate': NOW}]}
    service, gaps, _ = collect(roles={'job': {'trust': LAMBDA}}, answers={'ListRoles': listing}, finalize=True)
    role = by_name(service['roles'])['job']
    assert role['assume_role_policy'] == {'PolicyDocument': None} and role['service_trust_scope_status'] == 'unknown'
    assert [gap[:2] for gap in gaps] == [('partial', 'iam')]
