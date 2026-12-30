"""Exact modern exception identity across assessment domains."""

from dataclasses import replace

import pytest

from piarun.engine import path_of
from piarun.model import (
    GLOBAL, CheckedItem, Evidence, Finding, Inventory, Level, Outcome, Place, Resource, ResourceRef, RuleText,
)
from tests.pci_10a_member_candidate import accept_modern, member_exception_key


_UID = 'observed-uid'
_CASES = (
    ('ID-07', 'identity', 'rbac.authorization.k8s.io/rolebindings', '', {'subjects': [{'name': 'group-a'}]},
     {'subjects': [{'name': 'group-a'}, {'name': 'group-b'}]}),
    ('WI-01', 'workloads', 'core/pods', '', {'hostNetwork': True}, {'hostNetwork': True, 'hostPID': True}),
    ('WI-02', 'workloads', 'core/pods', 'app', {'runAsUser': 0}, {'runAsUser': 100, 'runAsNonRoot': False}),
    ('NET-07', 'network', 'core/services', '', {'sourceRanges': ['0.0.0.0/0']}, {'sourceRanges': ['::/0']}),
    ('SC-06', 'storage', 'core/persistentvolumeclaims', '', {'accessModes': ['ReadWriteMany']},
     {'accessModes': ['ReadWriteOnce']}),
    ('AD-01', 'admission', 'core/namespaces', '', {'enforce': 'privileged'}, {'enforce': 'baseline'}),
    ('CL-02', 'cluster', 'core/nodes', '', {'observedVersion': 'v1.35.0'}, {'observedVersion': 'v1.35.1'}),
)


def add_evidence(item, **values):
    return replace(item, evidence=Evidence({**item.evidence.values, **values}, item.evidence.source))


def finding_for(rule, item):
    return Finding(item.service, 'KSPM-' + rule, Level.WARNING, RuleText('Sample control'), (item,))


def exception(finding, item, uid):
    key = member_exception_key(finding.rule_id, item, uid)
    assert key and key.startswith('k2:')
    return {finding.service: {finding.rule_id: [f'{path_of(item)} {key}']}}


@pytest.mark.parametrize('case', _CASES, ids=[case[0] for case in _CASES])
def test_exception_requires_the_same_scope_instance_violation_and_rule(case):
    rule, service, kind, member, facts, changed = case
    location = Place('kubernetes', 'cluster-a', service, GLOBAL)
    scope = () if service in ('cluster', 'admission') else ('namespaces', 'team-a')
    ref = ResourceRef(location, kind, 'example', scope)
    item = CheckedItem(ref, Outcome.INSECURE, Evidence(facts, 'projection'), 'spec', member)
    item = add_evidence(item, uid=_UID, profile='policy-1', serverVersion='v1.36.8', serverMinor=36)
    original = finding_for(rule, item)
    inventory = Inventory.of([Resource(ref, properties={'uid': _UID})])
    approved = exception(original, item, _UID)
    assert accept_modern(original, approved, inventory).excepted == (item,)
    revised = add_evidence(item, profile='policy-2', serverVersion='v1.38.0', serverMinor=38)
    assert accept_modern(finding_for(rule, revised), approved, inventory).excepted == (revised,)
    for modified in (add_evidence(item, **changed), add_evidence(item, unseenField='new evidence')):
        assert not accept_modern(finding_for(rule, modified), approved, inventory).excepted
    assert not accept_modern(finding_for('WH-03', item), approved, inventory).excepted
    assert not accept_modern(original, {service: {original.rule_id: [path_of(item)]}}, inventory).excepted


def test_unnamed_exception_never_transfers_to_recreated_or_differently_scoped_objects():
    place = Place('kubernetes', 'cluster-a', 'identity', GLOBAL)
    ref = ResourceRef(place, 'rbac.authorization.k8s.io/rolebindings', 'app', ('namespaces', 'team-a'))
    item = CheckedItem(ref, Outcome.INSECURE, Evidence({'uid': _UID, 'subjects': ['group-a']}, 'projection'))
    initial = finding_for('ID-07', item)
    approved = exception(initial, item, _UID)
    for identity, uid in ((ref, 'replacement'), (replace(ref, within=('namespaces', 'team-b')), _UID),
                          (replace(ref, place=replace(place, account='cluster-b')), _UID)):
        changed = add_evidence(replace(item, resource=identity), uid=uid)
        inventory = Inventory.of([Resource(identity, properties={'uid': uid})])
        assert not accept_modern(finding_for('ID-07', changed), approved, inventory).excepted
    assert not accept_modern(initial, approved, Inventory()).excepted
    inventory = Inventory.of([Resource(ref, properties={'uid': _UID})])
    for outcome in (Outcome.SECURE, Outcome.UNKNOWN):
        observed = replace(item, outcome=outcome)
        assert not accept_modern(finding_for('ID-07', observed), approved, inventory).excepted


def test_subject_rule_and_container_reordering_does_not_change_violation_identity():
    location = Place('kubernetes', 'cluster-a', 'identity', GLOBAL)
    ref = ResourceRef(location, 'rbac.authorization.k8s.io/clusterrolebindings', 'app')
    first, second = {'verbs': ['get', 'list']}, {'verbs': ['patch']}
    item = CheckedItem(ref, Outcome.INSECURE, Evidence({
        'uid': _UID, 'subjects': [{'name': 'a'}, {'name': 'b'}], 'administrativeRules': [first, second],
        'containers': ['app', 'helper'], 'orderedEvidence': ['older', 'newer'],
    }, 'projection'))
    rule = 'KSPM-ID-01'
    key = member_exception_key(rule, item, _UID)
    ordered = add_evidence(item, subjects=[{'name': 'b'}, {'name': 'a'}], containers=['helper', 'app'],
                           administrativeRules=[second, {'verbs': ['list', 'get']}])
    assert member_exception_key(rule, ordered, _UID) == key
    added = add_evidence(item, administrativeRules=[first, second, {'verbs': ['delete']}])
    assert member_exception_key(rule, added, _UID) != key
    distinct = add_evidence(item, orderedEvidence=['newer', 'older'])
    assert member_exception_key(rule, distinct, _UID) != key


def test_absent_object_uses_named_target_and_nonresource_checked_field_stays_bound():
    place = Place('kubernetes', 'cluster-a', 'admission', GLOBAL)
    missing = CheckedItem(place, Outcome.INSECURE, Evidence({
        'reason': 'RequiredPolicyAbsent', 'unobservedTargets': [{'policy': 'missing-policy'}],
    }, 'projection'))
    initial = finding_for('AD-02', missing)
    approved = exception(initial, missing, None)
    assert accept_modern(initial, approved, Inventory()).excepted == (missing,)
    other = add_evidence(missing, unobservedTargets=[{'policy': 'another-policy'}])
    assert not accept_modern(finding_for('AD-02', other), approved, Inventory()).excepted

    cluster = replace(place, service='cluster')
    old = CheckedItem(cluster, Outcome.INSECURE, Evidence({'serverVersion': 'v1.35.1'}, 'projection'), 'serverVersion')
    new = add_evidence(old, serverVersion='v1.35.2')
    assert member_exception_key('KSPM-CL-01', old, None) != member_exception_key('KSPM-CL-01', new, None)
