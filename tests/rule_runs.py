"""Rules over data that a test has written: findings as a scan makes them, or the flagged items and the evidence of one rule.

Answers about a condition are True, False, or None if nobody knows.
"""
import copy
import datetime
import json

from piarun.contracts.paths import item_path
from piarun.engine import AssessmentEngine
from piarun.model import Outcome, freeze
from piarun.rules.answers import Truth
from piarun.rules.operators import ask
from ScoutSuite.bridge.conditions import judged
from ScoutSuite.bridge.evidence import EvidenceReader
from ScoutSuite.bridge.run import evaluate
from ScoutSuite.core.run_context import RunContext, get_current_run_context
from ScoutSuite.output.result_encoder import ScoutResultEncoder
from tests.contract.declared import PRODUCT, inventory_of, product_reader
from tests.contract.model_samples import ACCOUNT
from tests.fixtures import rules_folder


ON = {'enabled': True, 'level': 'danger'}
ANSWERS = {Truth.MET: True, Truth.NOT_MET: False, Truth.UNKNOWN: None}
OUTCOMES = {Outcome.INSECURE: True, Outcome.SECURE: False, Outcome.UNKNOWN: None}


def run_rules(ruleset, provider):
    """Puts findings into provider.services, as a scan does. provider: may have only services and service_list."""
    code = ruleset.provider
    for name, value in {'provider_code': code, 'account_id': ACCOUNT.account, 'partition': None, 'collection_status': None,
                        'metadata_path': PRODUCT / 'providers' / code / 'metadata.json'}.items():
        if not hasattr(provider, name):
            setattr(provider, name, value)
    evaluate(provider, get_current_run_context() or RunContext(provider=code), ruleset)


def flagged(rule, services, provider='aws'):
    """Items that a rule file of the product flags. rule: only its file name counts."""
    services = ScoutResultEncoder.to_dict(services)
    _, reader = product_reader(provider)
    declared, = reader.read({'rules': {rule.filename: [ON]}}, 'one rule').rules
    finding, = AssessmentEngine().evaluate(ACCOUNT, inventory_of(services), [declared])
    return [item_path(item) for item in finding.with_outcome(Outcome.INSECURE)]


def evidence_of(rule, services, items=()):
    """What the evidence policy of a rule says about the services, or None if the rule has none."""
    context = get_current_run_context() or RunContext(provider='aws')
    return EvidenceReader(services, inventory_of(ScoutResultEncoder.to_dict(copy.copy(services))), context).read(rule, items)


def decide(value, operator, expected):
    """What an operator answers about a value."""
    return ANSWERS[ask(operator, freeze(value), expected, datetime.datetime.now(datetime.timezone.utc)).truth]


def answers(services, path, conditions):
    """{item: whether it meets the conditions}"""
    return {item_path(item): OUTCOMES[item.outcome] for item in judged(services, path, conditions).items}


def objects_at(tree, parts):
    """Every object at a path, in which "id" stands for each name."""
    if not parts:
        return [tree]
    children = tree.values() if parts[0] == 'id' else [tree[parts[0]]] if parts[0] in tree else []
    return [found for child in children for found in objects_at(child, parts[1:])]


def nothing_of(rule):
    """The services after a complete collection that found no resource for a rule. {}: there is always one, as a Region."""
    path = json.loads((rules_folder('aws') / f'findings/{rule}.json').read_text(encoding='utf-8'))['path']
    service, *parts = path.split('.')
    region = parts[:2] == ['regions', 'id']
    way, found = parts[2 * region:], {}
    if 'id' not in way:
        return {}
    for name in reversed(way[:way.index('id')]):
        found = {one: found for one in (('users', 'groups', 'roles') if name.startswith('_ARG_') else (name,))}
    return {service: {'regions': {'one': found}} if region else found}
