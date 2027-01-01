"""A group is unused only if every service that can use it was part of the scan (X-123)."""
import pytest

from tests.contract.accounts.ec2_api import in_vpc, permission, security_group
from tests.contract.joined_services import FAR, ec2, group, join, regional
from tests.test_default_group_usage import SERVICES, default_group, flagged, scanned, unknown

RULE = 'ec2-unused-security-group'
OPTIONAL = ('emr', 'codebuild', 'awslambda')
GROUPS = [security_group('sg-used', [permission('tcp', 443)]), security_group('sg-free', [permission('tcp', 443)]),
          default_group('sg-closed')]


def finding_of(folder, services, groups=GROUPS):
    """Something uses the first group and nothing the others. "sg-closed" is a default group."""
    findings, found = scanned(folder, services, **{'ec2:DescribeSecurityGroups': in_vpc('SecurityGroups', groups)})
    return findings[RULE], found


@pytest.mark.parametrize('left_out', [[name] for name in OPTIONAL] + [list(OPTIONAL)], ids=', '.join)
def test_a_group_is_not_called_unused_if_a_service_was_left_out(left_out, tmp_path):
    finding, groups = finding_of(tmp_path, [name for name in SERVICES if name not in left_out])
    assert flagged(finding) == [] and unknown(finding) == {'sg-free': left_out}
    assert finding['assessment_status'] == 'incomplete'
    assert finding['evaluation_summary']['counts']['secure'] == 2, 'A known user, and a default group'
    assert groups['sg-free']['usage_unread_services'] == left_out and 'usage_unread_services' not in groups['sg-used']


def test_a_full_scan_gives_the_same_finding_as_before(tmp_path):
    finding, groups = finding_of(tmp_path, SERVICES)
    assert flagged(finding) == ['sg-free'] and unknown(finding) == {} and 'assessment_status' not in finding
    assert not any('usage_unread_services' in one for one in groups.values())


def test_default_groups_do_not_make_this_finding_incomplete(tmp_path):
    finding, groups = finding_of(tmp_path, ['ec2'], [default_group('sg-used'), default_group('sg-free')])
    assert (flagged(finding), unknown(finding)) == ([], {})
    assert finding['evaluation_summary']['assessment_status'] == 'evaluated'
    assert groups['sg-free']['usage_unread_services'] == list(OPTIONAL), 'Another rule asks for it'


def test_a_service_that_the_region_does_not_have_is_no_gap():
    elsewhere = {'emr': regional(FAR, vpcs={}), 'codebuild': regional(FAR, build_projects={}),
                 'awslambda': regional(FAR, functions={})}
    services = join({'ec2': ec2([{**group('sg-1'), 'usage_inventory_status': 'complete'}]), **elsewhere})
    (region,) = services['ec2']['regions'].values()
    found = region['vpcs']['vpc-1']['security_groups']['sg-1']
    assert found['usage_inventory_status'] == 'complete' and 'usage_unread_services' not in found
