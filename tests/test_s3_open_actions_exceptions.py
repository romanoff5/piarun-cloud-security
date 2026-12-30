"""Ticket 111: the findings of one open bucket policy statement are accepted, switched off and named one by one."""
import copy
import json
from types import SimpleNamespace

import pytest

from ScoutSuite.core.exceptions import RuleExceptions
from piarun.model import Outcome
from tests.contract.declared import evaluate, inventory_of, product_reader
from tests.test_p6b_danger_rules import bucket_policy, evaluate as scan, flagged, public


RULES = ('s3-bucket-world-policy-star', 's3-bucket-world-policy-arg', 's3-bucket-world-policy-other')
GET, PUT, STAR, OTHER = 's3-bucket-world-Get-policy', 's3-bucket-world-Put-policy', RULES[0], RULES[2]
READ, MIXED = public('s3:GetObject'), public(['s3:GetObject', 's3:RestoreObject'])
RESTORE = public('s3:RestoreObject')
PLACE = 's3.buckets.demo.policy.Statement.0'
SAVED = {OTHER: [PLACE, f'{PLACE} k1:99172aaafc6753a590898f88c90413c5']}  # As the report stored it before ticket 111.


@pytest.fixture
def judge(tmp_path):
    """What a scan of these statements finds, after the exceptions of a user were applied."""
    def run(*statements, accepted=None):
        services = bucket_policy(list(statements))
        findings = {}
        for rule in RULES:
            findings |= scan(rule, services, tmp_path)
        file = tmp_path / 'exceptions.js'
        file.write_text('exceptions =\n' + json.dumps({'s3': accepted or {}}), encoding='utf-8')
        RuleExceptions(str(file)).process(SimpleNamespace(services={'s3': {'findings': findings}}))
        return findings
    return run


def entries(findings, name, number=0):
    """What the report stores for an accepted item: its path, and the path with the key."""
    path = findings[name]['items'][number]
    return {name: [path, f"{path} {findings[name]['item_keys'][number]}"]}


def left(findings):
    """{finding: positions of the statements that are still reported}"""
    return {name: [int(item.rpartition('.')[2]) for item in items] for name, items in flagged(findings).items()}


def test_an_exception_hides_its_own_finding_only(judge):
    found = judge(MIXED)
    assert left(found) == {GET: [0], OTHER: [0]}
    assert left(judge(MIXED, accepted=entries(found, GET))) == {OTHER: [0]}
    assert left(judge(MIXED, accepted=entries(found, OTHER))) == {GET: [0]}
    assert left(judge(MIXED, accepted=entries(found, GET) | entries(found, OTHER))) == {}


def test_a_saved_exception_from_before_holds_for_its_statement_and_for_no_wider_one(judge):
    assert left(judge(RESTORE, accepted=SAVED)) == {}
    assert left(judge(MIXED, accepted=SAVED)) == {GET: [0], OTHER: [0]}


@pytest.mark.parametrize(('statement', 'name'), [
    (READ, GET), (RESTORE, OTHER), (public('s3:*'), STAR)], ids=(GET, OTHER, STAR))
def test_an_exception_holds_for_the_same_statement_at_another_place(judge, statement, name):
    accepted = entries(judge(statement), name)
    assert left(judge(statement, accepted=accepted)) == {}
    assert left(judge(public('s3:PutObject'), statement, accepted=accepted)) == {PUT: [0]}  # It follows the statement.


def test_an_exception_ends_when_the_statement_changes(judge):
    """The key of an item is made from the whole statement, so also the accepted kind is reported again."""
    assert left(judge(MIXED, accepted=entries(judge(READ), GET))) == {GET: [0], OTHER: [0]}
    more = public(['s3:RestoreObject', 's3:BypassGovernanceRetention'])
    assert left(judge(more, accepted=entries(judge(RESTORE), OTHER))) == {OTHER: [0]}
    assert left(judge(MIXED, accepted=entries(judge(public('s3:*')), STAR))) == {GET: [0], OTHER: [0]}


def test_an_old_entry_without_a_key_hides_its_own_finding_only_and_is_called_uncertain(judge):
    path = judge(READ)[GET]['items'][0]
    found = judge(MIXED, accepted={GET: [path]})
    assert left(found) == {OTHER: [0]} and found[GET]['uncertain_exceptions'] == [path]


def test_one_statement_is_one_item_of_a_finding_and_names_stay(judge):
    """The names are written down here, because saved exceptions and comparisons of reports hang on them."""
    found = judge(MIXED, public('s3:*'), RESTORE)
    assert left(found) == {GET: [0], OTHER: [0, 2], STAR: [1]}
    assert found[GET]['item_keys'] == [found[OTHER]['item_keys'][0]] and len(set(found[OTHER]['item_keys'])) == 2
    assert found[OTHER]['item_keys'] == [
        'k1:048724073131805af2c603aa74dd2881', 'k1:99172aaafc6753a590898f88c90413c5']
    assert judge(MIXED, public('s3:*'), RESTORE) == found


def reported(statement, switched_off=None):
    """Names of the findings for one statement. switched_off: one (rule file, number of its entry) of the default ruleset."""
    files, reader = product_reader('aws')
    chosen = copy.deepcopy({f'{rule}.json': files.read('rulesets/default.json')['rules'][f'{rule}.json'] for rule in RULES})
    if switched_off:
        chosen[switched_off[0]][switched_off[1]]['enabled'] = False
    ruleset = reader.read({'rules': chosen}, 'ticket-111')
    assert ruleset.problems == () and len(ruleset.rules) == 6 - bool(switched_off)
    bucket = {'id': 'one', 'name': 'one', 'policy_collection_status': 'success', 'policy': {'Statement': [statement]}}
    findings = evaluate(ruleset, inventory_of({'s3': {'buckets': {'one': bucket}, 'buckets_count': 1}}))
    return {name for name, finding in findings.items() if finding.with_outcome(Outcome.INSECURE)}


ENTRIES = {STAR: ('s3-bucket-world-policy-star.json', 0), OTHER: ('s3-bucket-world-policy-other.json', 0),
           **{f's3-bucket-world-{kind}-policy': ('s3-bucket-world-policy-arg.json', number)
              for number, kind in enumerate(('Delete', 'Get', 'List', 'Put'))}}


@pytest.mark.parametrize('name', ENTRIES)
def test_a_rule_that_is_switched_off_takes_no_other_finding_with_it(name):
    several = {'Effect': 'Allow', 'Principal': '*', 'Resource': '*', 'NotAction': 's3:DeleteBucket'}
    everything = reported(several)
    assert everything == set(ENTRIES) - {STAR}
    assert reported(several, ENTRIES[name]) == everything - {name}


def test_every_action_belongs_to_one_rule_also_when_that_is_switched_off():
    """E-75, E-79: whoever switches it off accepts open statements for every action. The others do not take its place."""
    assert reported(public('s3:*')) == {STAR} and reported(public('s3:*'), ENTRIES[STAR]) == set()
