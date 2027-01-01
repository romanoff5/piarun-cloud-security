"""An object that a rule profile names is decided, or the report says that it is missing. It never looks like a met need."""
import pytest

from piarun.contracts.azure import to_payload
from piarun.scan.azure.profile_report import with_profile
from piarun.scan.azure.replay import replay, replayed_report
from piarun.scan.azure.rule_profile import check_profile
from tests.contract.azure_bridge_harness import FIRST, RUN, SECOND, Cloud, arm_id, record
from tests.contract.azure_profile_cases import (
    CMK, DISK, POLICY, cloud_with_disk, decided, disks, document, lacking, named)
from tests.contract.azure_report_cases import finding, tenant_cloud


def test_a_named_object_is_decided_in_any_spelling():
    identity, cloud = cloud_with_disk()
    report = decided(disks(identity.upper()), cloud, {'virtualmachines'})
    assert [item.resource.id for item in finding(report, CMK).flagged] == [identity] and named(report) == []


def test_a_named_object_that_was_not_collected_is_a_gap_and_no_silent_pass():
    identity, cloud = cloud_with_disk()
    report = decided(disks(identity + '-wrong'), cloud, {'virtualmachines'})
    assert named(report) == [('failed', f'rule_profile.cmk_disk_ids:{identity}-wrong')]
    assert lacking(report) == {CMK} and not report.results.is_complete


@pytest.mark.parametrize('services', [{'virtualmachines'}, {'storageaccounts'}])
def test_an_object_that_nobody_asked_to_assess_is_named_and_no_failure(services):
    """Also if the subscription has a typing error: then the disk looks like one of a subscription that was not selected."""
    wrong = arm_id(FIRST, DISK, 'data') if services == {'storageaccounts'} else arm_id(SECOND, DISK, 'data')
    report = decided(disks(wrong), cloud_with_disk()[1], services)
    assert named(report) == [('unsupported', f'rule_profile.cmk_disk_ids:{wrong}')] and not report.results.is_complete


def test_an_alert_that_a_subscription_outside_the_assessment_needs_is_named():
    def alert(subscription):
        return document({'platform': {'monitor': {'activity_alerts': [{
            'scope': f'/subscriptions/{subscription}', 'category': 'Administrative', 'operation': 'Synthetic/write'}]}}})

    assert named(decided(alert(FIRST), tenant_cloud(), {'loggingmonitoring'})) == []
    report = decided(alert(SECOND), tenant_cloud(), {'loggingmonitoring'})
    assert named(report) == [('unsupported', f'rule_profile.activity_alerts:/subscriptions/{SECOND}')]
    assert 'azure.monitor.required-activity-log-alert' in lacking(report)


@pytest.mark.parametrize('answered', [POLICY.lower(), POLICY])
def test_a_policy_of_entra_id_is_decided_or_named(answered):
    """The rule compares as written. Graph writes small letters. If it did not, the policy must not look harmless."""
    cloud = tenant_cloud()
    cloud.replies['/v1.0/identity/conditionalAccess/policies'] = [{
        'id': answered, 'displayName': 'Synthetic', 'state': 'enabled',
        'conditions': {'users': {'excludeUsers': ['cccccccc-0000-4000-8000-000000000001'], 'excludeGroups': [],
                                 'excludeRoles': []}}}]
    profile = document({'identity': {'conditional_access_policy_ids': [POLICY]}}, optional_reads=['aad.conditional_access'])
    report = decided(profile, cloud, {'aad'})
    flagged = finding(report, 'azure.entra.conditional-access-exclusion').flagged
    assert (len(flagged), len(named(report))) == ((1, 0) if answered == POLICY.lower() else (0, 1))


def role_cloud(defined, custom, with_subscription, name):
    """Assignments of one role in two subscriptions. defined: the subscriptions that list it."""
    cloud, kind = tenant_cloud(), '/providers/Microsoft.Authorization/'
    for subscription in (FIRST, SECOND):
        scope = f'/subscriptions/{subscription}'
        written = f'{scope if with_subscription else ""}{kind}roleDefinitions/{name}'
        if subscription in defined:
            cloud.put(subscription, 'Microsoft.Authorization/roleDefinitions', record(
                f'{scope}{kind}roleDefinitions/{name}' if custom else written,
                properties={'type': 'CustomRole' if custom else 'BuiltInRole'}))
            cloud.put(subscription, 'Microsoft.Authorization/roleAssignments', record(
                f'{scope}{kind}roleAssignments/{subscription}', properties={
                    'roleDefinitionId': written, 'scope': scope, 'principalId': SECOND, 'principalType': 'User'}))
    return cloud


@pytest.mark.parametrize('with_subscription', [True, False])
@pytest.mark.parametrize('custom', [True, False])
@pytest.mark.parametrize('defined', [(FIRST,), (FIRST, SECOND)])
@pytest.mark.parametrize('prefix', ['', f'/subscriptions/{FIRST}/providers/Microsoft.Authorization/roleDefinitions/'])
def test_a_privileged_role_is_found_wherever_it_is_and_however_arm_writes_it(prefix, defined, custom, with_subscription):
    """Microsoft documents both forms of the identifier of a role, in role definitions and in assignments."""
    profile = document({'identity': {'privileged_arm_role_ids': [prefix + POLICY]}})
    report = decided(profile, role_cloud(defined, custom, with_subscription, POLICY.lower()), {'rbac'}, (FIRST, SECOND))
    assert len(finding(report, 'azure.rbac.privileged-active-assignment').flagged) == len(defined) and named(report) == []


VM, NETWORK = 'Microsoft.Compute/virtualMachines', 'Microsoft.Network/virtualNetworks'


def beside_a_clean_rule(kind, subscription):
    """A profile with an object that is missing, and other rules of its service that find nothing."""
    if kind == NETWORK:
        return {'network'}, {'network': {'required_vnet_flow_log_ids': [arm_id(subscription, NETWORK, 'missing')]}}
    return {'virtualmachines'}, {'compute': {'cmk_disk_ids': [arm_id(subscription, DISK, 'missing')],
                                             'trusted_launch_vm_ids': [arm_id(FIRST, VM, 'vm')]}}


@pytest.mark.parametrize('kind', [NETWORK, DISK])
@pytest.mark.parametrize(('subscription', 'status'), [(FIRST, 'failed'), (SECOND, 'unsupported')])
def test_a_missing_object_leaves_no_clean_rule_beside_it_and_a_replay_agrees(kind, subscription, status):
    cloud = Cloud().put(FIRST, VM, record(arm_id(FIRST, VM, 'vm'), properties={'securityProfile': {
        'securityType': 'TrustedLaunch', 'uefiSettings': {'secureBootEnabled': True, 'vTpmEnabled': True}}}))
    services, settings = beside_a_clean_rule(kind, subscription)
    profile = document({'infrastructure': settings})
    report = decided(profile, cloud, services)
    assert [found for found, _ in named(report)] == [status] and len(report.results.findings) > 1
    assert lacking(report) == {one.rule_id for one in report.results.findings}
    checked = check_profile(profile)
    again = replay(to_payload(report), 'later', checked.rules(RUN.time, (FIRST,)))
    repeated = with_profile(replayed_report(again), again.scopes, checked)
    assert repeated.results.findings == report.results.findings
    assert repeated.results.inventory == report.results.inventory


def test_a_role_that_no_subscription_has_is_a_gap():
    report = decided(document({'identity': {'privileged_arm_role_ids': [POLICY]}}), tenant_cloud(), {'rbac'}, (FIRST, SECOND))
    assert named(report) == [('failed', f'rule_profile.privileged_arm_role_ids:{POLICY}')]
