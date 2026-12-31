"""Whether a group with a port that is open to everyone is used, if something that can use it was not read (X-122).

Whole scans with the ruleset `detailed`. Its rules for groups in use and for unused groups are the only ones that report SSH.
"""
import pytest

from tests.contract.accounts.ec2_api import in_vpc, permission, security_group
from tests.contract.aws_account import REGION
from tests.contract.faults import FAULTS
from tests.contract.joined_services import ec2, group, join, regional
from tests.test_default_group_usage import SERVICES, SOURCES, flagged, scanned, unknown

IN_USE, NOT_USED = (f'ec2-security-group-opens-SSH-port-to-all-{name}' for name in ('in_use', 'not_used'))
SSH_FOR_ALL = permission('tcp', 22, source='0.0.0.0/0')
GROUPS = [security_group('sg-used', [SSH_FOR_ALL]), security_group('sg-free', [SSH_FOR_ALL]),
          security_group('sg-inside', [permission('tcp', 22)])]


def findings_with(folder, services=SERVICES, **answers):
    """(finding about groups in use, finding about unused groups). Something uses "sg-used"."""
    groups = in_vpc('SecurityGroups', GROUPS)
    findings, _ = scanned(folder, services, 'detailed.json', **{'ec2:DescribeSecurityGroups': groups, **answers})
    return findings[IN_USE], findings[NOT_USED]


@pytest.mark.parametrize('source', SOURCES)
def test_an_open_port_stays_reported_and_its_use_is_unknown(source, tmp_path):
    operation, service, answers = SOURCES[source]
    in_use, not_used = findings_with(tmp_path, **{**answers, operation: FAULTS['denied']})
    for finding, reported in ((in_use, 'sg-used'), (not_used, 'sg-free')):
        assert flagged(finding) == [reported] and finding['assessment_status'] == 'incomplete'
        assert unknown(finding) == {'sg-free': [service]}, 'Neither secure nor certainly unused'
    assert (in_use['level'], not_used['level']) == ('danger', 'warning')


def test_both_findings_are_complete_if_everything_was_read(tmp_path):
    for finding, reported in zip(findings_with(tmp_path), ('sg-used', 'sg-free')):
        assert flagged(finding) == [reported] and unknown(finding) == {} and 'assessment_status' not in finding


def test_a_service_that_was_not_selected_was_not_read_either(tmp_path):
    for finding in findings_with(tmp_path, services=['ec2']):
        assert unknown(finding) == {'sg-free': ['emr', 'codebuild', 'awslambda']}


@pytest.mark.parametrize('ranges, use', [
    (['0.0.0.0/0'], 'unknown'), (['::/0'], 'unknown'), (['0.0.0.0/1', '128.0.0.0/1'], 'unknown'),
    (['10.0.0.0/8'], 'not_applicable'), ([], 'not_applicable')])
def test_the_use_matters_only_if_the_group_lets_everyone_in(ranges, use):
    services = join({'ec2': ec2([{**group('sg-1', {'22': ranges}), 'usage_inventory_status': 'complete'}])})
    found = services['ec2']['regions'][REGION]['vpcs']['vpc-1']['security_groups']['sg-1']
    assert found['open_group_use'] == use and ('usage_unread_services' in found) == (use == 'unknown')
    assert found['usage_inventory_status'] == 'complete', 'The rule for unused groups does not change (X-123)'


@pytest.mark.parametrize('interfaces, services', [('complete', ['emr', 'codebuild']), ('failed', ['ec2', 'emr', 'codebuild'])])
def test_a_saved_report_gets_the_same_answer_again(interfaces, services):
    """The first answer changes `usage_inventory_status`, so the second time it no longer speaks of the interfaces alone."""
    groups = [{**group(name, {'22': ranges}), 'usage_inventory_status': interfaces}
              for name, ranges in (('sg-1', ['0.0.0.0/0']), ('sg-2', []))]
    first = join({'ec2': ec2(groups), 'awslambda': regional(functions={}, functions_inventory_status='failed'),
                  'emr': regional(vpcs={}), 'codebuild': regional(build_projects={})}, selected=['ec2', 'awslambda'])
    again = join(first, selected=['ec2', 'awslambda'])
    for joined in (first, again):
        found = joined['ec2']['regions'][REGION]['vpcs']['vpc-1']['security_groups']
        assert found['sg-1']['usage_unread_services'] == [*services, 'awslambda']
        assert found['sg-2']['usage_unread_services'] == ['awslambda']
        assert {one['usage_inventory_status'] for one in found.values()} == {'failed'}
