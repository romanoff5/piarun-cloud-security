"""M08 ALB TLS 1.2 protocol floor and unknown/inapplicable listener evidence."""
import json
from types import SimpleNamespace

import pytest

from tests.rule_runs import run_rules
from ScoutSuite.core.rule_evidence import classify_alb_listener_tls
from ScoutSuite.bridge.rulesets import Ruleset
from ScoutSuite.core.run_context import RunContext
from tests.fixtures import ROOT


RULES = ROOT / 'piarun/providers/aws/rules'
RULE = RULES / 'findings/elbv2-older-ssl-policy.json'
CATALOG = RULES / 'catalogs/alb-tls-2026-12.json'


def test_alb_tls_catalog_version_and_policy_sets():
    data = json.loads(CATALOG.read_text(encoding='utf-8'))
    assert data['schema_version'] == 1
    assert data['catalog_version'] == '2026.12.0'
    assert data['review_date'] == '2026-12-31'
    assert data['owner']
    assert all(link.startswith('https://') for link in data['reference_urls'])
    current = set(data['allows_tls_1_2_or_newer_only'])
    legacy = set(data['allows_tls_before_1_2'])
    assert current.isdisjoint(legacy)
    assert 'ELBSecurityPolicy-TLS13-1-3-2021-06' in current
    assert 'ELBSecurityPolicy-TLS13-1-2-PQ-2025-09' in current
    assert 'ELBSecurityPolicy-2016-08' in legacy
    assert 'ELBSecurityPolicy-TLS13-1-0-2021-06' in legacy
    assert 'ELBSecurityPolicy-TLS13-1-1-2021-06' in legacy


def test_alb_protocol_floor_classifies_all_four_states():
    assert classify_alb_listener_tls({
        'Protocol': 'HTTPS',
        'SslPolicy': 'ELBSecurityPolicy-TLS13-1-3-2021-06'
    }) == 'secure'
    assert classify_alb_listener_tls({
        'Protocol': 'HTTPS',
        'SslPolicy': 'ELBSecurityPolicy-TLS13-1-0-2021-06'
    }) == 'insecure'
    assert classify_alb_listener_tls({
        'Protocol': 'HTTPS',
        'SslPolicy': 'ELBSecurityPolicy-TLS13-NEWER-2027-01'
    }) == 'unknown'
    assert classify_alb_listener_tls({'Protocol': 'HTTPS'}) == 'unknown'
    assert classify_alb_listener_tls({'Protocol': 'HTTP'}) == 'not_applicable'
    assert classify_alb_listener_tls({'Protocol': None}) == 'unknown'


# The policies that X-106 added, with the oldest version of TLS in the tables of AWS (read on 2026-12-31):
# https://docs.aws.amazon.com/elasticloadbalancing/latest/application/describe-ssl-policies.html, and /network/ for 2015-05.
ADDED = {'FS-1-1-2019-08': 1.1, 'FS-2018-06': 1.0, '2015-05': 1.0, 'FS-1-2-2019-08': 1.2, 'FS-1-2-Res-2019-08': 1.2,
         'FS-1-2-Res-2020-10': 1.2, 'TLS13-1-3-RFC9151-FIPS-2023-07': 1.3, 'TLS13-1-2-RFC9151-FIPS-2023-07': 1.2,
         'TLS13-1-2-Ext0-RFC9151-FIPS-2023-07': 1.2, 'TLS13-1-2-RFC9151-INTEROP1-FIPS-2023-07': 1.2,
         'TLS13-1-2-RFC9151-INTEROP2-FIPS-2023-07': 1.2, 'TLS13-1-2-RFC9151-INTEROP3-FIPS-2023-07': 1.2,
         'TLS13-1-2-RFC9151-INTEROP4-FIPS-2023-07': 1.2, 'TLS13-1-3-CNSA2-INTEROP1-FIPS-PQ-2026-07': 1.3,
         'TLS13-1-2-CNSA2-INTEROP2-FIPS-PQ-2026-07': 1.2}


@pytest.mark.parametrize('name, oldest', ADDED.items())
def test_the_policies_that_were_missing(name, oldest):
    for protocol in ('HTTPS', 'TLS'):
        found = classify_alb_listener_tls({'Protocol': protocol, 'SslPolicy': 'ELBSecurityPolicy-' + name})
        assert found == ('insecure' if oldest < 1.2 else 'secure')


def test_the_rule_reports_every_policy_that_the_catalog_calls_too_old():
    """The catalog decides the answer and the rule names the listener. A policy in only one is not shown."""
    data = json.loads(CATALOG.read_text(encoding='utf-8'))
    (_, _, reported), = json.loads(RULE.read_text(encoding='utf-8'))['conditions'][1:]
    assert sorted(reported) == sorted(data['allows_tls_before_1_2'])
    assert len(data['allows_tls_before_1_2'] + data['allows_tls_1_2_or_newer_only']) == 47


def test_elbv2_legacy_rule_id_and_checked_counts_with_unknown_tls(tmp_path):
    selected = {
        'about': 'Synthetic M08 ALB TLS only',
        'rules': {'elbv2-older-ssl-policy.json': [
            {'enabled': True, 'level': 'warning'}
        ]}
    }
    filename = tmp_path / 'rule.json'
    filename.write_text(json.dumps(selected), encoding='utf-8')
    listeners = {
        'modern': {'Protocol': 'HTTPS',
                   'SslPolicy': 'ELBSecurityPolicy-TLS13-1-2-2021-06'},
        'legacy': {'Protocol': 'HTTPS', 'SslPolicy': 'ELBSecurityPolicy-2016-08'},
        'forward secrecy': {'Protocol': 'TLS', 'SslPolicy': 'ELBSecurityPolicy-FS-2018-06'},
        'unknown': {'Protocol': 'HTTPS', 'SslPolicy': 'ELBSecurityPolicy-TLS13-NEXT'},
        'denied': {'Protocol': 'HTTPS', 'SslPolicy': None},
        'plaintext': {'Protocol': 'HTTP'},
    }
    provider = SimpleNamespace(
        services={'elbv2': {'regions': {'us-east-1': {
            'vpcs': {'vpc-1': {'lbs': {'lb-1': {'listeners': listeners}}}}
        }}}},
        service_list=['elbv2']
    )
    context = RunContext('aws').setup()
    try:
        run_rules(Ruleset('aws', str(filename)), provider)
        finding = provider.services['elbv2']['findings']['elbv2-older-ssl-policy']
        assert finding['items'] == [
            'elbv2.regions.us-east-1.vpcs.vpc-1.lbs.lb-1.listeners.forward secrecy.SslPolicy',
            'elbv2.regions.us-east-1.vpcs.vpc-1.lbs.lb-1.listeners.legacy.SslPolicy'
        ]
        assert finding['flagged_items'] == 2
        assert finding['level'] == 'warning'
        assert finding['evaluation_summary']['counts'] == {
            'secure': 1, 'insecure': 2, 'unknown': 2, 'not_applicable': 1
        }
        assert finding['assessment_status'] == 'incomplete'
        assert finding['evaluation_summary']['unknown_resources'] == [
            'elbv2.regions.us-east-1.vpcs.vpc-1.lbs.lb-1.listeners.unknown',
            'elbv2.regions.us-east-1.vpcs.vpc-1.lbs.lb-1.listeners.denied'
        ]
        assert context.collection_issues == [{
            'status': 'partial', 'scope': 'elbv2',
            'reason_code': 'RuleEvidenceUnknown', 'region': 'us-east-1'
        }]
    finally:
        context.cleanup()
