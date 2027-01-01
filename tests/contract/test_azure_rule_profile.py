"""Rule profiles for Azure: every setting works, nothing wrong passes for a requirement, and named objects are found."""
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
from piarun.scan.azure.profile_objects import SETTINGS
from piarun.scan.azure.rule_profile import check_profile, load_profile
from tests.contract.azure_bridge_harness import FIRST, RUN, arm_id
from tests.contract.azure_profile_cases import DISK, POLICY, disks, document
from tests.contract.azure_report_cases import assessed, report_of


EXAMPLE = Path(__file__).parents[2] / 'docs/azure/rule-profile-example.json'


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
    assert {(setting.service, kind) for setting in SETTINGS.values() for kind in setting.kinds} <= read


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
    (document({'platform': {'monitor': {'activity_alerts': [{'scope': 'x', 'category': 'a', 'operation': 'b'}]}}}),
     'activity_alerts[0].scope'),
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


@pytest.mark.parametrize('setting', [name for name, setting in SETTINGS.items() if setting.service])
def test_each_setting_names_exactly_the_rules_that_it_turns_on(setting):
    def only(data):
        kept = {name: value if name == setting else only(value) for name, value in data.items()
                if name == setting or isinstance(value, dict)}
        return {name: value for name, value in kept.items() if value}

    example = json.loads(EXAMPLE.read_text(encoding='utf-8'))
    profile = check_profile({**example, 'settings': only(example['settings'])})
    assert {rule.id for rule in profile.rules(RUN.time)} - {rule.id for rule in rules()} == set(SETTINGS[setting].rules)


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
