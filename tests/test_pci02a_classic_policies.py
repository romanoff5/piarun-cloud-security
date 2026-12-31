"""X-10: every policy of every Classic Load Balancer is judged, also in the second Region and with a name used twice.

https://docs.aws.amazon.com/elasticloadbalancing/2012-06-01/APIReference/API_CreateLoadBalancerPolicy.html: a name is unique
among the policies of one load balancer. Predefined policies name themselves in the attribute Reference-Security-Policy.
"""
import json
from pathlib import Path

import pytest

from ScoutSuite.providers.utils import get_non_provider_id
from tests.contract import adapter_current as scanner
from tests.contract.accounts import edge
from tests.contract.aws_account import SyntheticAccount
from tests.fixtures import rules_folder


OLD, NEW = 'ELBSecurityPolicy-2016-08', 'ELBSecurityPolicy-TLS-1-2-2017-01'
SAME = 'tls'
PRODUCT = Path(__file__).resolve().parents[1] / 'ScoutSuite'


def balancer(old):
    return {'listener': ('HTTPS', 443), 'logs': True, 'policy': (SAME, old)}


def scan(tmp_path, balancers, regions=('us-east-1',)):
    """(flagged paths, policies by Region) of an account that has the same load balancers in each Region."""
    # The scanner asks for the Regions that are not enabled.
    account = SyntheticAccount({**edge.classic_account(balancers), 'ec2:DescribeRegions': {'Regions': []}})
    elb = scanner.scan_aws(account, ('elb',), tmp_path, regions=list(regions)).results()['services']['elb']
    return elb['findings']['elb-older-ssl-policy']['items'], {name: elb['regions'][name]['elb_policies'] for name in regions}


@pytest.mark.parametrize('names', [('a', 'b'), ('b', 'a')])
def test_the_same_name_with_another_content_is_judged_separately(tmp_path, names):
    flagged, regions = scan(tmp_path, dict(zip(names, (balancer(False), balancer(True)))))
    policies = regions['us-east-1']
    assert {policy['load_balancers'][0]: policy['reference_security_policy'] for policy in policies.values()} == {
        names[0]: 'modern', names[1]: 'legacy'}
    assert [policies[path.split('.')[4]]['load_balancers'] for path in flagged] == [[names[1]]]
    assert get_non_provider_id(SAME) not in policies  # An old exception must not decide which of them it meant.


def test_equal_policies_stay_one_item_with_its_former_id(tmp_path):
    flagged, regions = scan(tmp_path, {'a': balancer(True), 'b': balancer(True)})
    policy_id = get_non_provider_id(SAME)
    assert flagged == [f'elb.regions.us-east-1.elb_policies.{policy_id}.reference_security_policy']
    assert regions['us-east-1'][policy_id]['load_balancers'] == ['a', 'b']


def test_a_name_that_another_region_uses_is_still_read(tmp_path):
    flagged, _ = scan(tmp_path, {'a': balancer(True)}, ('us-east-1', 'eu-west-1'))
    assert sorted(path.split('.')[2] for path in flagged) == ['eu-west-1', 'us-east-1']


@pytest.mark.parametrize('reference, verdict', [(OLD, 'legacy'), (NEW, 'modern')])
def test_a_predefined_policy_keeps_its_verdict_and_its_name(tmp_path, reference, verdict):
    flagged, regions = scan(tmp_path, {'a': balancer(reference)})
    policy, = regions['us-east-1'].values()
    assert (policy['reference_security_policy'], policy['reference_policy_name']) == (verdict, reference)
    assert len(flagged) == (verdict == 'legacy')


def test_a_report_from_before_the_repair_is_judged_correctly_when_it_is_evaluated_again(tmp_path):
    scan(tmp_path, {'a': balancer(OLD)})
    database = next(tmp_path.rglob('scoutsuite_results*.js'))
    text, field = database.read_text(encoding='utf-8'), '"reference_security_policy": "%s"'
    assert text.count(field % 'legacy') == 1
    database.write_text(text.replace(field % 'legacy', field % OLD), encoding='utf-8')
    findings = scanner.replay(tmp_path).results()['services']['elb']['findings']
    assert findings['elb-older-ssl-policy']['flagged_items'] == 1


def test_the_report_can_show_every_flagged_policy():
    """The page of the finding was empty: it was told to show a single value, and one open element hid all later policies."""
    rule = json.loads((rules_folder('aws') / 'findings/elb-older-ssl-policy.json').read_text(encoding='utf-8'))
    template = PRODUCT / 'output/data/html/partials/aws/services.elb.regions.id.elb_policies.html'
    assert rule['path'] == rule['display_path'] + '.reference_security_policy'
    text = template.read_text(encoding='utf-8')
    assert text.count('<div') == text.count('</div>')
    assert '{{value_or_none load_balancers}}' in text
