"""Every evidence policy belongs to exactly one service, and the old names still lead to it."""
import collections
import json
from types import SimpleNamespace

import pytest

from ScoutSuite.core import finding_confidence, rule_evidence
from ScoutSuite.core.evidence import owners
from ScoutSuite.core.evidence.policies import OBSERVED_FIELDS_POLICY
from tests.fixtures import ROOT


# Services that own a policy of rules in other services, and why nobody is surprised: the module says so in its first line.
OF_SEVERAL_SERVICES = {'backup-workload-arn-evidence-v1': 'backup', 'p5d-cross-account-v1': 's3'}
WITHOUT_A_RULE = {'identitycenter-admin-managed-policy-v1'}
# Names that programs and tests import from the two modules. They were there before ticket 97.
NAMES = {
    rule_evidence: """CLASSIFIERS OBSERVED_FIELDS_POLICY OBSERVED_TYPES P5B_EVIDENCE_FIELDS SCOPED_POLICIES UNREAD_VALUES _walk_resources
        evaluate_rule_evidence evidence_policy_of EvidencePolicy classify_policy_log_retention""",
    finding_confidence: """ATTACK_PATH_POLICIES MONITORING_POLICIES POTENTIAL_EXPOSURE_POLICIES RECOVERY_POLICIES TLS_POLICIES
        build_finding_confidence"""}


def _policies(service):
    module = owners.SERVICES[service]
    return [*module.POLICIES, *getattr(module, 'BOUND', {})]


def _rules():
    """{evidence policy: services of its rules}"""
    found = collections.defaultdict(set)
    for path in (ROOT / 'ScoutSuite/providers').glob('*/rules/findings/*.json'):
        rule = json.loads(path.read_text(encoding='utf-8'))
        if rule.get('evidence_policy', OBSERVED_FIELDS_POLICY) != OBSERVED_FIELDS_POLICY:
            found[rule['evidence_policy']].add(rule['path'].split('.')[0])
    return found


def test_every_policy_has_exactly_one_owner():
    owned = collections.Counter(policy for service in owners.SERVICES for policy in _policies(service))
    assert set(owned.values()) == {1} and set(owned) == set(_rules()) | WITHOUT_A_RULE and OBSERVED_FIELDS_POLICY not in owned


def test_a_policy_belongs_to_the_service_of_its_rules():
    for policy, services in _rules().items():
        service, = [name for name in owners.SERVICES if policy in _policies(name)]
        assert (OF_SEVERAL_SERVICES[policy] if len(services) > 1 else min(services)) == service, policy
        assert owners.owner_of(policy) is owners.SERVICES[service]


@pytest.mark.parametrize('table', ['POLICIES', 'BOUND'])
def test_a_second_owner_is_an_error(monkeypatch, table):
    monkeypatch.setitem(owners.SERVICES, 'other', SimpleNamespace(**{table: {'kms-automatic-rotation-v1': None}}))
    with pytest.raises(ValueError, match='two owners, one of them is other'):
        owners.merged('POLICIES', 'BOUND')


@pytest.mark.parametrize('service', owners.SERVICES)
def test_a_service_speaks_about_its_own_policies_only(service):
    module = owners.SERVICES[service]
    assert module.__doc__.startswith('Evidence about ') and _policies(service)
    assert {*getattr(module, 'AROUND', {}), *getattr(module, 'CLAIMS', {})} <= set(_policies(service))


def test_old_names_still_work():
    assert [name for module, names in NAMES.items() for name in names.split() if not hasattr(module, name)] == []
    classifiers = [classify for module in owners.SERVICES.values() for classify in module.POLICIES.values()]
    assert set(rule_evidence.CLASSIFIERS.values()) == set(classifiers)
    assert all(getattr(rule_evidence, classify.__name__) is classify for classify in classifiers)
