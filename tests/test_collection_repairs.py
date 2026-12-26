"""Faults that the record of collection showed, X-40 to X-43 in docs/pci/PCI-02/DISAGREEMENTS.md."""
import json

import pytest

from ScoutSuite.core.run_context import RunContext
from ScoutSuite.providers.aws.resources.coverage_reconciliation import reconcile_m10q_coverage
from tests.collection import record
from tests.collection.account import GeneratedAccount
from tests.contract.aws_errors import denied


ALONE = {'cloudformation:DescribeStacks'}  # Asked for one stack by name, so there is no second page.


@pytest.mark.parametrize('service', record.SERVICES)
def test_every_page_is_read(service):
    assert set(record.whole(service)['second_page_not_read']) <= ALONE


def test_a_group_has_the_users_of_every_page():
    groups = record.whole('iam')['resources']['groups'].values()
    assert groups and all(len(set(group['users'])) == 4 for group in groups)


def test_load_balancers_without_the_list_of_security_groups_leave_a_report():
    code, inventory, gaps = record.scan(['ec2', 'elbv2'], GeneratedAccount(refused={'ec2:DescribeSecurityGroups': denied()}))
    vpcs = inventory['elbv2']['regions']['eu-west-1']['vpcs'].values()
    assert code == 200
    assert any(balancer['security_groups'] for vpc in vpcs for balancer in vpc['lbs'].values())
    assert ['ec2', 'denied', 'AccessDenied', 'eu-west-1'] in gaps


@pytest.mark.parametrize('services, reason', [
    ({'ec2': {'regions': {'eu-west-1': {'vpcs': {'vpc-1': {'instances': {'x': {'id': None}}}}}}}},
     'EC2InstanceIdentityUnknown'),
    ({'ecr': {'regions': {'eu-west-1': {'repositories': {'x': {'repository_arn': None}}}}}}, 'RepositoryIdentityUnknown')])
def test_a_resource_without_an_identity_is_a_gap(services, reason):
    context = RunContext('aws').setup()
    try:
        reconcile_m10q_coverage(services, list(services), '111111111111')
        issues = list(context.collection_issues)
    finally:
        context.cleanup()
    assert [issue['reason_code'] for issue in issues if reason in issue['reason_code']]


def _access_points(policy):
    account = GeneratedAccount()
    generated = account.answer

    def answer(model, operation, parameters):
        found = generated(model, operation, parameters)
        return {'Policy': policy} if operation == 'GetMultiRegionAccessPointPolicy' else found

    account.answer = answer
    _, inventory, gaps = record.scan(['s3'], account)
    points = inventory['s3']['advanced']['multi_region_access_points'].values()
    return list(points), {gap[2] for gap in gaps if 'MultiRegion' in gap[2]}


@pytest.mark.parametrize('policy, status, proposed, gap', [
    ({'Established': {'Policy': '{"Statement": []}'}, 'Proposed': {'Policy': '{"Statement": []}'}}, 'verified', False, False),
    ({'Established': {'Policy': '{"Statement": []}'}, 'Proposed': {'Policy': '{"Id": "new"}'}}, 'verified', True, False),
    ({'Proposed': {'Policy': '{"Id": "new"}'}}, 'unknown', True, True),
    ({'Established': {'Policy': 'no JSON'}}, 'unknown', False, True)],
    ids=['in force', 'a change is on its way', 'only proposed', 'unreadable'])
def test_the_policy_of_a_multi_region_access_point(policy, status, proposed, gap):
    points, gaps = _access_points(policy)
    assert points and {point['policy_status'] for point in points} == {status}
    assert {'proposed_policy_document' in point for point in points} == {proposed}
    assert all(point['policy_document'] == json.loads('{"Statement": []}') for point in points if status == 'verified')
    assert bool(gaps) == gap
