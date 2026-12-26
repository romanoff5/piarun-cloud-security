"""Rule files and rulesets that were repaired after the comparison of both engines (docs/pci/PCI-04/ENGINE-DIFFERENCES.md).

Both engines judge each case, because the files serve both. Items are named as in the report, because exceptions name them.
"""
import functools
import json

import pytest

from tests.contract import adapter_current as scanner
from tests.contract.accounts import network
from tests.contract.accounts.ec2_api import in_vpc, permission, security_group
from tests.contract.aws_account import SyntheticAccount
from tests.contract.declared import PRODUCT
from tests.engine_choice import chosen
from tests.engine_comparison.by_hand import firewall, network_policy
from tests.engine_comparison.judging import INSECURE, SECURE, UNKNOWN, ask_new, ask_today
from tests.engine_comparison.rule_by_rule import refused
from tests.engine_comparison.rule_files import all_rules, scanner_ruleset


ENGINES = {'inherited': ask_today, 'piarun': ask_new}
rules_of = functools.cache(all_rules)


def judged(engine, provider, rule, services, issues=()):
    """({item in the report: outcome}, whether data is missing)"""
    rules = rules_of(provider)
    verdict = ENGINES[engine](rules.only(rules.names.index(rule)), services, issues)[0]
    return {path: outcome for outcome, path in verdict.items.values()}, verdict.lacks_data


TRAFFIC = 'computeengine.projects.one.firewalls.one.allowed_traffic.'
MARK = '.permissive_ports'
OPEN_TO_ALL = 'computeengine-firewall-rule-opens-all-ports-to-all'
SENSITIVE = 'computeengine-firewall-rule-opens-sensitive-port-to-all'
FIREWALLS = {
    'all ports': ('computeengine-firewall-rule-allows-all-ports', firewall('443', '0-65535'),
                  {'tcp.0': SECURE, 'tcp.1': INSECURE}),
    'internal': ('computeengine-firewall-rule-allows-internal-traffic', firewall('443', '1-65535'),
                 {'tcp.0': SECURE, 'tcp.1': INSECURE}),
    'internal, other source': ('computeengine-firewall-rule-allows-internal-traffic',
                               firewall('0-65535', source_ranges=['192.0.2.0/24']), {'tcp.0': SECURE}),
    'range': ('computeengine-firewall-rule-allows-port-range', firewall('443', '8000-9000', '0-65535'),
              {'tcp.0': SECURE, 'tcp.1': INSECURE, 'tcp.2': SECURE}),
    'all ports to all': (OPEN_TO_ALL, firewall('443', '0-65535'), {'tcp.0': SECURE, 'tcp.1': INSECURE}),
    'all ports to one network': (OPEN_TO_ALL, firewall('0-65535', source_ranges=['192.0.2.0/24']), {'tcp.0': SECURE}),
    'sensitive port': (SENSITIVE, firewall('443', '22'), {'tcp.0': SECURE, 'tcp.1': INSECURE}),
    'denied': (OPEN_TO_ALL, firewall('0-65535', action='denied'), {'tcp.0': SECURE}),
    'disabled': (OPEN_TO_ALL, firewall('0-65535', disabled=True), {'tcp.0': SECURE}),
    'two protocols': (OPEN_TO_ALL, firewall(allowed_traffic={'tcp': ['0-65535'], 'icmp': ['Portless Protocol']}),
                      {'tcp.0': INSECURE, 'icmp.0': SECURE}),
    'no direction': (OPEN_TO_ALL, firewall('443', '0-65535', direction=None), {'tcp.0': SECURE, 'tcp.1': UNKNOWN}),
    'nothing is allowed': (OPEN_TO_ALL, firewall(allowed_traffic={}, action='denied'), {}),
}


@pytest.mark.parametrize('engine', ENGINES)
@pytest.mark.parametrize('rule, services, expected', FIREWALLS.values(), ids=list(FIREWALLS))
def test_every_port_of_a_firewall_rule_is_judged(engine, rule, services, expected):
    named = {f'{TRAFFIC}{port}{MARK if outcome == INSECURE else ""}': outcome for port, outcome in expected.items()}
    assert judged(engine, 'gcp', rule, services) == (named, UNKNOWN in expected.values())


@pytest.mark.parametrize('engine', ENGINES)
def test_an_open_port_is_named_although_a_part_could_not_be_read(engine):
    items, lacks_data = judged(engine, 'gcp', OPEN_TO_ALL, firewall('0-65535'), refused('computeengine'))
    assert items == {f'{TRAFFIC}tcp.0{MARK}': INSECURE} and lacks_data


INGRESS = 'networkpolicy-unrestricted-cluster-network-ingress'
SPEC = 'network_policy.v1-networking-k8s-io.resources.one.data.spec'
PORTS, PODS = [{'port': 443, 'protocol': 'TCP'}], [{'podSelector': {'matchLabels': {'from': 'web', 'ports': 'none'}}}]
POLICIES = {
    'everything': ([{}], INSECURE), 'everything, written out': ([{'from': None, 'ports': None}], INSECURE),
    'everything, empty lists': ([{'ports': [], 'from': []}], INSECURE),
    'the second rule lets everything in': ([{'ports': PORTS, 'from': PODS}, {}], INSECURE),
    'only some ports': ([{'ports': PORTS}], SECURE), 'only some pods': ([{'from': PODS}], SECURE),
    'some ports and pods': ([{'from': PODS, 'ports': PORTS}], SECURE), 'nothing': ([], SECURE), 'no rules': (None, SECURE)}


@pytest.mark.parametrize('engine', ENGINES)
@pytest.mark.parametrize('ingress, outcome', POLICIES.values(), ids=list(POLICIES))
def test_a_network_policy_is_open_if_one_rule_has_no_limit(engine, ingress, outcome):
    """An omitted or empty list means everyone: https://kubernetes.io/docs/reference/kubernetes-api/policy-resources/"""
    assert judged(engine, 'kubernetes', INGRESS, network_policy(ingress)) == ({SPEC: outcome}, False)


@pytest.mark.parametrize('engine', ENGINES)
def test_a_network_policy_after_a_collection_error(engine):
    items, lacks_data = judged(engine, 'kubernetes', INGRESS, network_policy([{}]), refused('network_policy'))
    assert items == {SPEC: INSECURE} and lacks_data


UNUSED = 'iam-unused-credentials-not-disabled'
ROOT, LONG_AGO, FRESH = '<root_account>', '2020-01-01T00:00:00+00:00', '2999-01-01T00:00:00+00:00'


def _report(owner, **changes):
    row = {'user': owner, 'name': owner, 'password_enabled': 'not_supported', 'password_last_used': LONG_AGO,
           'access_key_1_active': 'false', 'access_key_1_last_used_date': None,
           'access_key_2_active': 'false', 'access_key_2_last_used_date': None, **changes}
    return {'iam': {'credential_reports': {'one': {name: value for name, value in row.items() if value is not Ellipsis}}}}


REPORTS = {
    'root without keys': (_report(ROOT), SECURE),
    'root with an old key': (_report(ROOT, access_key_1_active='true', access_key_1_last_used_date=LONG_AGO), INSECURE),
    'root with an old second key': (_report(ROOT, access_key_2_active='true', access_key_2_last_used_date=LONG_AGO), INSECURE),
    'root with a key in use': (_report(ROOT, access_key_1_active='true', access_key_1_last_used_date=FRESH), SECURE),
    'root with an unknown key': (_report(ROOT, access_key_1_active=..., access_key_1_last_used_date=LONG_AGO), UNKNOWN),
    'root without a password state': (_report(ROOT, password_enabled=...), UNKNOWN),
    'root with another password state': (_report(ROOT, password_enabled='no_information'), UNKNOWN),
    'user with this password state': (_report('anna'), UNKNOWN),
    'user with an old password': (_report('anna', password_enabled='true'), INSECURE),
    'user without a password': (_report('anna', password_enabled='false'), SECURE),
    'nobody knows whose': (_report(ROOT, user=...), UNKNOWN)}


@pytest.mark.parametrize('engine', ENGINES)
@pytest.mark.parametrize('services, outcome', REPORTS.values(), ids=list(REPORTS))
def test_only_the_password_state_of_the_root_user_is_no_gap(engine, services, outcome):
    items, _ = judged(engine, 'aws', UNUSED, services)
    assert items == {'iam.credential_reports.one' + ('.unused_credentials' if outcome == INSECURE else ''): outcome}


GROUPS = 'ec2.regions.eu-west-1.vpcs.one.security_groups.'
CIDR = '.rules.ingress.protocols.TCP.ports.22.cidrs.0.CIDR'
SSH = 'ec2-security-group-opens-SSH-port-to-all'


def _groups(cidr='0.0.0.0/0'):
    rules = {'ingress': {'protocols': {'TCP': {'ports': {'22': {'cidrs': [{'CIDR': cidr}]}}}}}}
    groups = {'used': {'rules': rules, 'used_by': {'ec2': {}}}, 'unused': {'rules': rules}}
    return {'ec2': {'regions': {'eu-west-1': {'vpcs': {'one': {'security_groups': groups}}}}}}


BEFORE = {suffix: f'ec2.regions.eu-west-1.vpcs.vpc-1.security_groups.{group}{CIDR}'
          for suffix, group in (('in_use', 'sg-ssh'), ('not_used', 'sg-spare'))}


def _account_with_an_unused_group():
    account = network.bad()
    spare = in_vpc('SecurityGroups', [security_group('sg-spare', [permission('tcp', 22, source='0.0.0.0/0')])])
    answers = account['ec2:DescribeSecurityGroups'], spare
    return {**account, 'ec2:DescribeSecurityGroups': lambda request: {
        'SecurityGroups': [group for answer in answers for group in answer(request)['SecurityGroups']]}}


def _enabled(provider, ruleset):
    """[(rule ID, level)] of a ruleset of the product."""
    content = json.loads((PRODUCT / 'providers' / provider / 'rules/rulesets' / ruleset).read_text(encoding='utf-8'))
    return [(rule.key, rule.level) for rules in scanner_ruleset(provider, content).rules.values() for rule in rules
            if rule.enabled]


def test_open_ssh_keeps_both_rule_ids_and_their_levels():
    found = [entry for entry in _enabled('aws', 'detailed.json') if entry[0].startswith(SSH)]
    assert sorted(found) == [(f'{SSH}-in_use', 'danger'), (f'{SSH}-not_used', 'warning')]


@pytest.mark.parametrize('engine', ['inherited', None])
def test_exceptions_for_both_rules_about_open_ssh_still_work(tmp_path, engine):
    """The items of BEFORE come from a scan before the repair, when one entry of the ruleset made both rules."""
    accepted = {'ec2': {f'{SSH}-{suffix}': [item] for suffix, item in BEFORE.items()}}
    (tmp_path / 'accepted.js').write_text('exceptions =\n' + json.dumps(accepted), encoding='utf-8')
    with chosen(engine):
        run = scanner.scan_aws(SyntheticAccount(_account_with_an_unused_group()), network.SERVICES, tmp_path,
                               ruleset='detailed.json', exceptions=str(tmp_path / 'accepted.js'))
    findings = run.results()['services']['ec2']['findings']
    for suffix, item in BEFORE.items():
        assert findings[f'{SSH}-{suffix}']['excepted_items'] == [item]
        assert item not in findings[f'{SSH}-{suffix}']['items']


@pytest.mark.parametrize('engine', ENGINES)
@pytest.mark.parametrize('suffix, group', [('in_use', 'used'), ('not_used', 'unused')])
def test_open_ssh_is_reported_once_by_use(engine, suffix, group):
    everyone, somebody = (judged(engine, 'aws', f'{SSH}-{suffix}', _groups(cidr))[0] for cidr in ('0.0.0.0/0', '192.0.2.0/24'))
    assert everyone == {f'{GROUPS}{name}{CIDR}': INSECURE if name == group else SECURE for name in ('used', 'unused')}
    assert set(somebody.values()) == {SECURE}


@pytest.mark.parametrize('engine', ENGINES)
@pytest.mark.parametrize('suffix', ['in_use', 'not_used'])
def test_open_ssh_without_an_address_or_access(engine, suffix):
    assert set(judged(engine, 'aws', f'{SSH}-{suffix}', _groups(None))[0].values()) <= {UNKNOWN, SECURE}
    items, lacks_data = judged(engine, 'aws', f'{SSH}-{suffix}', _groups(), refused('ec2'))
    assert INSECURE in items.values() and lacks_data


def test_the_azure_ruleset_has_all_its_rules_in_the_right_place():
    folder = PRODUCT / 'providers/azure/rules'
    content = json.loads((folder / 'rulesets/cis-1.2.0.json').read_text(encoding='utf-8'))
    assert set(content) == {'about', 'rules'}
    assert [name for name in content['rules'] if not (folder / 'findings' / name).is_file()] == []
    enabled = dict(_enabled('azure', 'cis-1.2.0.json'))
    assert {'appservice-ftp-deployment-enabled', 'appservice-tls-v1-supported', 'create_update_security_solution_exist',
            'delete_security_solution_exist', 'logging-monitoring-profile-does-not-capture-all-activities'} <= set(enabled)
    assert 'logging-monitoring-logging-key-vault-disabled' not in enabled
