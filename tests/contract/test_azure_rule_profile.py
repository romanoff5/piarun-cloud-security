"""Rule profiles for Azure: every setting can be used, nothing wrong is taken for a requirement, and named objects are found."""
import asyncio
import copy
import dataclasses
import json
from pathlib import Path

import pytest

from piarun.contracts import SchemaError
from piarun.contracts.azure import from_payload, sealed, to_payload
from piarun.model import freeze
from piarun.rules.azure import AzureProfile, rules
from piarun.scan.azure import AZURE_CATALOG
from piarun.scan.azure.profile_objects import _KNOWN, NOT_COLLECTED
from piarun.scan.azure.rule_profile import check_profile, load_profile
from tests.contract.azure_bridge_harness import FIRST, RUN, SECOND, arm_id, assess, finding_of, outcomes, record, source_of
from tests.contract.azure_report_cases import assessed, report_of, tenant_cloud



EXAMPLE = Path(__file__).parents[2] / 'docs/azure/rule-profile-example.json'
DISK, CMK = 'Microsoft.Compute/disks', 'azure.compute.managed-disk-cmk-required'
POLICY = 'DDDDDDDD-0000-4000-8000-00000000000A'


def document(settings=None, **fields):
    return {'format': 'piarun-azure-rule-profile', 'format_version': 1, 'name': 'synthetic', 'version': '1',
            'settings': settings or {}, **fields}


def disks(*identities):
    return document({'infrastructure': {'compute': {'cmk_disk_ids': list(identities)}}})


def leaves(data):
    return {name for value in data.values() if isinstance(value, dict) for name in leaves(value)} | set(data)


def fields(baseline):
    nested = [getattr(baseline, field.name) for field in dataclasses.fields(baseline)]
    return {field.name for field in dataclasses.fields(baseline)} | {
        name for value in nested if dataclasses.is_dataclass(value) for name in fields(value)}


def test_the_example_has_every_setting_and_turns_on_every_rule():
    example = load_profile(EXAMPLE)
    assert leaves(example.document['settings']) - {'ids', 'max_age_days'} == fields(AzureProfile())
    chosen = {rule.id for rule in example.rules(RUN.time)}
    assert len(chosen) == 64 and {rule.id for rule in rules()} < chosen


def test_a_profile_without_settings_is_the_baseline():
    assert [rule.id for rule in check_profile(document()).rules(RUN.time)] == [rule.id for rule in rules()]


def test_every_named_kind_is_one_that_a_collector_reads():
    read = {(operation.service, operation.kind) for operation in AZURE_CATALOG.operations}
    assert {(service, kind) for _, service, kinds in _KNOWN.values() for kind in kinds} <= read


@pytest.mark.parametrize(('data', 'field'), [
    ([], 'profile'),
    (document(format='other'), 'profile.format'),
    (document(format_version=2), 'profile.format'),
    (document(name='<b>'), 'profile.name'),
    (document(extra=1), 'profile.extra'),
    (document({'storage': {}}), 'settings.storage'),
    (document({'infrastructure': {'blob_storage': {'require_cmk': 'yes'}}}), 'blob_storage.require_cmk'),
    (document({'infrastructure': {'blob_storage': {'minimum_tls_version': 'TLS9'}}}), 'settings.infrastructure.blob_storage'),
    (document({'infrastructure': {'blob_recovery': {'blob_soft_delete_days': 0}}}), 'settings.infrastructure.blob_recovery'),
    (document({'infrastructure': {'blob_recovery': {'blob_soft_delete_days': None}}}), 'blob_soft_delete_days'),
    (document({'infrastructure': {'network': {'udp_admin_ports': []}}}), 'udp_admin_ports'),
    (document({'infrastructure': {'network': {'udp_admin_ports': [70000]}}}), 'udp_admin_ports'),
    (disks(), 'cmk_disk_ids'),
    (disks('example-disk'), 'cmk_disk_ids[0]'),
    (disks(arm_id(FIRST, 'Microsoft.Compute/virtualMachines', 'vm')), 'cmk_disk_ids[0]'),
    (disks(arm_id(FIRST, DISK, 'one'), arm_id(FIRST, DISK, 'ONE')), 'cmk_disk_ids'),
    (document({'platform': {'defender': {'assessments': {'ids': []}}}}), 'assessments.max_age_days'),
    (document({'platform': {'monitor': {'activity_alerts': [{'scope': 'x', 'category': 'a', 'operation': 'b'}]}}}), 'scope[0]'),
    (document(optional_reads=['aad.users']), 'optional_reads[0]'),
    (document(optional_reads=['rbac.deny_assignments'] * 2), 'optional_reads'),
    (document({'identity': {'conditional_access_policy_ids': [POLICY]}}), 'conditional_access_policy_ids'),
])
def test_what_cannot_be_used_is_refused_with_its_place(data, field):
    with pytest.raises(SchemaError) as refused:
        check_profile(data)
    assert field in str(refused.value)


def test_a_message_has_no_value_of_the_file():
    with pytest.raises(SchemaError) as refused:
        check_profile(disks('SENSITIVE-VALUE'))
    assert 'SENSITIVE' not in str(refused.value)


def test_a_name_that_occurs_twice_is_refused(tmp_path):
    path = tmp_path / 'profile.json'
    path.write_text(json.dumps(document())[:-1] + ', "settings": {}}', encoding='utf-8')
    with pytest.raises(SchemaError):
        load_profile(path)


def decided(profile, cloud, services, requested=(FIRST,)):
    profile = check_profile(profile)
    chosen = {'rules': profile.rules(RUN.time, requested), 'profile': profile}
    return asyncio.run(assess(cloud, services, requested=requested, source=source_of(cloud, enabled=profile.optional_reads),
                              **chosen))


def cloud_with_disk():
    identity = arm_id(FIRST, DISK, 'data')
    return identity, tenant_cloud().put(FIRST, DISK, record(identity, properties={
        'encryption': {'type': 'EncryptionAtRestWithPlatformKey'}}))


def named(results):
    return [gap.operation for gap in results.inventory.gaps if gap.reason == NOT_COLLECTED]


def test_a_named_object_is_decided_in_any_spelling():
    identity, cloud = cloud_with_disk()
    results, = decided(disks(identity.upper()), cloud, {'virtualmachines'}).subscriptions
    assert outcomes(finding_of(results, CMK)) == {identity: 'insecure'} and named(results) == []


def test_a_named_object_that_was_not_collected_is_a_gap_and_no_silent_pass():
    identity, cloud = cloud_with_disk()
    wrong = identity + '-wrong'
    results, = decided(disks(wrong), cloud, {'virtualmachines'}).subscriptions
    assert named(results) == [f'rule_profile.cmk_disk_ids:{wrong}']
    assert finding_of(results, CMK).lacks_data and not results.is_complete


def test_objects_that_were_not_selected_are_no_gaps():
    identity, cloud = cloud_with_disk()
    elsewhere = disks(identity, arm_id(SECOND, DISK, 'other'))
    results, = decided(elsewhere, cloud, {'virtualmachines'}).subscriptions
    assert named(results) == []
    other, = decided(disks(identity + '-wrong'), cloud, {'storageaccounts'}).subscriptions
    assert named(other) == []


def test_an_identifier_of_entra_id_can_have_capital_letters():
    cloud = tenant_cloud()
    cloud.replies['/v1.0/identity/conditionalAccess/policies'] = [{
        'id': POLICY.lower(), 'displayName': 'Synthetic', 'state': 'enabled',
        'conditions': {'users': {'excludeUsers': ['cccccccc-0000-4000-8000-000000000001'], 'excludeGroups': [],
                                 'excludeRoles': []}}}]
    profile = document({'identity': {'conditional_access_policy_ids': [POLICY]}}, optional_reads=['aad.conditional_access'])
    tenant = decided(profile, cloud, {'aad'}).tenant
    assert outcomes(finding_of(tenant, 'azure.entra.conditional-access-exclusion')) == {POLICY.lower(): 'insecure'}
    assert named(tenant) == []


@pytest.mark.parametrize('with_subscription', [True, False])
@pytest.mark.parametrize('custom', [True, False])
def test_a_privileged_role_is_found_however_arm_writes_it(custom, with_subscription):
    """Microsoft documents both forms of the identifier of a role, in role definitions and in assignments."""
    scope, kind, name = f'/subscriptions/{FIRST}', '/providers/Microsoft.Authorization/', POLICY.lower()
    written = f'{scope if with_subscription else ""}{kind}roleDefinitions/{name}'
    defined = f'{scope}{kind}roleDefinitions/{name}' if custom else written
    assignment = f'{scope}{kind}roleAssignments/{FIRST}'
    cloud = tenant_cloud()
    cloud.put(FIRST, 'Microsoft.Authorization/roleDefinitions', record(
        defined, properties={'type': 'CustomRole' if custom else 'BuiltInRole'}))
    cloud.put(FIRST, 'Microsoft.Authorization/roleAssignments', record(
        assignment, properties={'roleDefinitionId': written, 'scope': scope, 'principalId': SECOND, 'principalType': 'User'}))
    wanted = f'{scope}{kind}roleDefinitions/{name}' if custom else POLICY
    results, = decided(document({'identity': {'privileged_arm_role_ids': [wanted]}}), cloud, {'rbac'}).subscriptions
    assert outcomes(finding_of(results, 'azure.rbac.privileged-active-assignment')) == {assignment: 'insecure'}
    assert named(results) == []


def test_only_a_report_with_a_profile_has_the_new_version():
    report = report_of(assessed())
    assert to_payload(report)['azure_details']['version'] == 1 and 'rule_profile' not in to_payload(report)['azure_details']
    details = dataclasses.replace(report.details, rule_profile=freeze(document()))
    payload = to_payload(dataclasses.replace(report, details=details))
    assert payload['azure_details']['version'] == 2
    assert from_payload(copy.deepcopy(payload)).details.rule_profile == freeze(document())
    payload['azure_details']['version'] = 1
    with pytest.raises(SchemaError):
        from_payload(sealed(payload))
