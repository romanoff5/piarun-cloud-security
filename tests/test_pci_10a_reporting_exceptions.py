"""Verify exact member exceptions with the existing engine and schema 1 candidate."""

from dataclasses import replace
from hashlib import sha256

from piarun.contracts import from_schema_1, to_schema_1
from piarun.contracts.json_text import dump, thaw
from piarun.engine import accept, path_of
from piarun.model import Results
from tests.test_pci_10a_engine_identities import _assess, _two_containers, _USER
from tests.test_pci_10a_engine_integration import RUN
from tests.test_pci_10a_reporting import candidate
from tests.test_pci_10a_workloads import ACCOUNT


def _named_member(item):
    """Proposed modern key input binds the member to the observed cluster, object instance and declaration."""
    identity = (item.resource.place.account, item.resource.names, item.setting, item.key, thaw(item.evidence.values))
    digest = sha256(dump(identity).encode('ascii')).hexdigest()
    return replace(item, key=f'k1:{digest[:32]}')


def _item_keys(finding):
    return replace(finding, items=tuple(_named_member(item) for item in finding.items))


def test_keyed_member_exception_round_trips_and_follows_reordered_containers(candidate):
    original, inventory = _assess(_USER, _two_containers())
    keyed = _item_keys(original)
    target, = (item for item in keyed.flagged if item.evidence.values['runAsUser'] == 0)
    entry = {'workloads': {_USER: [path_of(target), f'{path_of(target)} {target.key}']}}
    reordered, later_inventory = _assess(_USER, _two_containers(reversed_order=True))
    accepted, = accept([_item_keys(reordered)], entry, later_inventory)
    assert accepted.excepted == (target,)
    report = Results(ACCOUNT, RUN, ('workloads',), inventory, (accepted,))
    saved, = from_schema_1(to_schema_1(report)).results.findings
    assert saved.excepted == (target,)
    assert saved.numbers == (2, 1, 1, 0, 0, 0)


def test_keyed_exception_does_not_transfer_to_recreated_resource():
    original, _ = _assess(_USER, _two_containers())
    old_member = _named_member(original.flagged[0])
    entry = {'workloads': {_USER: [path_of(old_member), f'{path_of(old_member)} {old_member.key}']}}
    same_path = _two_containers()
    recreated = replace(same_path, properties={**same_path.properties, 'uid': 'recreated-instance'})
    fresh, inventory = _assess(_USER, recreated)
    keyed = _item_keys(fresh)
    assert accept([keyed], entry, inventory) == (keyed,)
