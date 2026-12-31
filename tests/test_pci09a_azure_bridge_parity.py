"""The earlier and the isolated Azure route decide alike about the one rule that has an alias, and say where they do not."""

import asyncio
import dataclasses

import pytest

from ScoutSuite.bridge.azure_identity import EQUIVALENT_RULES, LegacyAliases, legacy_item_path
from ScoutSuite.bridge.rulesets import Ruleset
from piarun.model import CheckedItem, Evidence, FindingStatus, Inventory, Outcome, Place, Results
from piarun.rules.azure import rules
from tests.contract import adapter_current as scanner
from tests.contract.azure_bridge_harness import RUN, Cloud, arm_id, assess, finding_of, record
from tests.contract.other_accounts import azure_storage_account


SUBSCRIPTION = '00000000-0000-0000-0000-000000000001'  # The one of the adapter for the earlier route.
KIND = 'Microsoft.Storage/storageAccounts'
RULE, = EQUIVALENT_RULES
CASES = {
    'insecure': {'Plain': False}, 'secure': {'safe': True}, 'missing': {'silent': None}, 'empty': {},
    'mixed': {'Plain': False, 'other': False, 'safe': True, 'silent': None}, 'denied': None,
}


def earlier(states, folder):
    """(paths of flagged items, whether the finding lacks data) of the inherited route."""
    def accounts():
        if states is None:
            raise PermissionError('synthetic denial')
        found = [azure_storage_account(name, https_only=state) for name, state in states.items()]
        for account in found:
            account.id = arm_id(SUBSCRIPTION, KIND, account.name)
        return found

    saved = scanner.scan_azure_storage(accounts, folder).results()
    finding = saved['services']['storageaccounts']['findings'][RULE.legacy_rule_id]
    return finding['items'], finding.get('assessment_status') == 'incomplete', finding['level']


def isolated(states):
    cloud = Cloud(subscriptions=(SUBSCRIPTION,))
    if states is None:
        cloud.replies[f'/subscriptions/{SUBSCRIPTION}/providers/{KIND}'] = 403
    else:
        cloud.put(SUBSCRIPTION, KIND, *(record(arm_id(SUBSCRIPTION, KIND, name), properties={
            'supportsHttpsTrafficOnly': state}) for name, state in states.items()))
    results, = asyncio.run(assess(cloud, {'storageaccounts'}, requested=(SUBSCRIPTION,))).scopes
    return results


@pytest.mark.parametrize('case', CASES)
def test_both_routes_flag_the_same_accounts_and_admit_the_same_gaps(case, tmp_path):
    items, incomplete, level = earlier(CASES[case], tmp_path)
    results = isolated(CASES[case])
    finding, aliases = finding_of(results, RULE.rule_id), LegacyAliases(results)
    assert aliases.paths(RULE.legacy_rule_id) == sorted(items)
    assert (finding.lacks_data, finding.level.value) == (incomplete, level)
    assert len(items) == sum(state is False for state in (CASES[case] or {}).values())
    for path in items:
        found = aliases.find(RULE.legacy_rule_id, path)
        assert found.resource.id.startswith(f'/subscriptions/{SUBSCRIPTION}/') and found.outcome is Outcome.INSECURE


def test_only_shown_equivalents_have_an_alias():
    earlier_ids = {rule.id for rule in Ruleset('azure', 'default').rules}
    current_ids = {rule.id for rule in rules()}
    assert {rule.legacy_rule_id for rule in EQUIVALENT_RULES} == {'storageaccount-account-allowing-clear-text'} <= earlier_ids
    assert {rule.rule_id for rule in EQUIVALENT_RULES} <= current_ids
    assert not earlier_ids & current_ids
    aliases = LegacyAliases(isolated(CASES['insecure']))
    path, = aliases.paths(RULE.legacy_rule_id)
    assert aliases.find('keyvault-not-recoverable', path) is None
    assert aliases.find(RULE.legacy_rule_id, path + 'x') is None


def test_a_path_that_fits_two_items_fits_none():
    results = isolated(CASES['insecure'])
    finding = finding_of(results, RULE.rule_id)
    item, = finding.flagged
    shouted = dataclasses.replace(item, resource=dataclasses.replace(item.resource, id=item.resource.id.upper()))
    doubled = dataclasses.replace(finding, items=(item, shouted, dataclasses.replace(shouted, key='third')))
    aliases = LegacyAliases(dataclasses.replace(results, findings=(doubled,)))
    path = legacy_item_path(RULE, item)
    assert aliases.find(RULE.legacy_rule_id, path) is None and aliases.ambiguous == {(RULE.legacy_rule_id, path)}


def test_an_item_of_the_service_has_no_earlier_path():
    place = Place('azure', SUBSCRIPTION, 'storageaccounts', 'global')
    with pytest.raises(ValueError, match='no earlier path'):
        legacy_item_path(RULE, CheckedItem(place, Outcome.INSECURE, Evidence({'x': 1}, 'synthetic')))
    assert LegacyAliases(Results(Place('azure', SUBSCRIPTION), RUN, inventory=Inventory())).paths(RULE.legacy_rule_id) == []
    assert finding_of(isolated({}), RULE.rule_id).status is FindingStatus.NOT_APPLICABLE
