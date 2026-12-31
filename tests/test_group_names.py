"""The name of a security group is chosen by the customer: no name means that it was not read (X-119)."""
import pytest

from tests.contract.joined_services import ec2, group, place
from tests.test_p6b_danger_rules import evaluate

UNUSED, DEFAULT = 'ec2-unused-security-group', 'ec2-default-security-group-in-use'
WORDS = ('unknown', 'failed', 'denied', 'partial', 'unavailable', 'n/a')
NAMES = [*WORDS, 'Unknown', 'FAILED', 'web']
NOT_READ = [{'name': None}, {'name': ''}, {'name': ['web']}, {}]


def judged(rule, tmp_path, **fields):
    """The finding for one group that nothing uses, with these fields in place of its name."""
    services = {'ec2': ec2([group('sg-1')])}
    found = place(services, 'ec2', 'security_groups', 'sg-1')
    del found['name']
    found.update({'usage_inventory_status': 'complete', 'default_group_use': 'not_applicable', 'is_default_configuration': False,
                  **fields})
    finding, = evaluate(rule, services, tmp_path).values()
    return finding


def answers(finding):
    return {kind for kind, number in finding['evaluation_summary']['counts'].items() if number}


@pytest.mark.parametrize('name', NAMES)
def test_an_unused_group_is_reported_whatever_its_name(name, tmp_path):
    finding = judged(UNUSED, tmp_path, name=name)
    assert finding['flagged_items'] == 1 and answers(finding) == {'insecure'}
    assert finding.get('assessment_status') != 'incomplete'


@pytest.mark.parametrize('name', NAMES)
def test_a_group_with_another_name_is_not_the_default_group(name, tmp_path):
    finding = judged(DEFAULT, tmp_path, name=name)
    assert finding['flagged_items'] == 0 and answers(finding) == {'secure'}
    assert finding.get('assessment_status') != 'incomplete'


@pytest.mark.parametrize('rule', [UNUSED, DEFAULT])
@pytest.mark.parametrize('fields', NOT_READ, ids=['none', 'empty', 'no text', 'absent'])
def test_a_group_without_a_name_that_was_read_stays_incomplete(rule, fields, tmp_path):
    finding = judged(rule, tmp_path, **fields)
    assert finding['assessment_status'] == 'incomplete' and answers(finding) == {'unknown'}


@pytest.mark.parametrize('name', NAMES)
@pytest.mark.parametrize('rule, unread', [
    (UNUSED, {'usage_inventory_status': 'failed'}), (DEFAULT, {'is_default_configuration': 'unknown'})])
def test_the_other_facts_of_the_group_still_have_to_be_read(rule, unread, name, tmp_path):
    finding = judged(rule, tmp_path, name=name, **unread)
    assert finding['assessment_status'] == 'incomplete' and answers(finding) == {'unknown'}
