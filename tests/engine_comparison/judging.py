"""What each engine says about the same collected data. The new one is asked over the bridge, as in a scan."""
import collections
import contextlib
import copy
import functools
import logging
from types import SimpleNamespace
from unittest.mock import patch

from policyuniverse import expander_minimizer

import ScoutSuite
from piarun.engine import AssessmentEngine, path_of
from piarun.model import Outcome
from piarun.rules.rulesets import Ruleset as NewRuleset
from ScoutSuite.bridge import run as bridge
from ScoutSuite.core import conditions, utils
from ScoutSuite.core.processingengine import ProcessingEngine
from ScoutSuite.core.run_context import RunContext
from ScoutSuite.providers.aws.provider import AWSProvider
from tests.contract.canonical import status_of
from tests.contract.declared import PRODUCT
from tests.engine_comparison.rule_files import ACCOUNT


INSECURE, SECURE, UNKNOWN = 'insecure', 'secure', 'unknown'
FAILED = 'error'
EXPAND = expander_minimizer._expand_wildcard_action
# items: {path without the marked setting: (outcome, path in the report)}. FAILED: the rule ended with an error, and today's
# engine then forgets every item.
Verdict = collections.namedtuple('Verdict', 'level status lacks_data items')


@contextlib.contextmanager
def quietly():
    """Errors of rules are results here. They are neither printed nor kept."""
    logger = logging.getLogger('scout')
    before, logger.disabled = logger.disabled, True
    try:
        yield
    finally:
        logger.disabled = before
        ScoutSuite.ERRORS_LIST.clear()


@functools.cache
def _expanded(pattern):
    return tuple(EXPAND(pattern))


def _expand(pattern):
    """The same actions of AWS for the same pattern, without going through the list of all actions every time."""
    return list(_expanded(pattern)) if isinstance(pattern, str) else EXPAND(pattern)


def _provider(code, services, issues):
    return SimpleNamespace(
        provider_code=code, account_id=ACCOUNT, services=copy.deepcopy(services), service_list=list(services),
        partition='aws' if code == 'aws' else None, metadata_path=PRODUCT / 'providers' / code / 'metadata.json',
        COLLECTION_SCOPE_ALIASES=AWSProvider.COLLECTION_SCOPE_ALIASES if code == 'aws' else {},
        collection_status={'issues': list(issues)})


def _verdict(finding, items):
    failed = bool(items) and finding['checked_items'] == 0
    return Verdict(finding['level'], status_of(finding), finding.get('assessment_status') == 'incomplete',
                   {'*': (FAILED, '*')} if failed else items)


def ask_today(rules, services, issues=()):
    """[verdict of today's engine, or None if it has no finding], in the order of the rules."""
    seen, original = collections.defaultdict(dict), utils.evaluate_item

    def evaluate_item(everything, path, rule, add_suffix):
        name, unknown = '.'.join(map(str, path)), len(rule.undetermined_items)
        seen[id(rule)]['*'] = FAILED, '*'  # Stays if the next line raises an error.
        reported = original(everything, path, rule, add_suffix)
        del seen[id(rule)]['*']
        outcome = INSECURE if reported else UNKNOWN if len(rule.undetermined_items) > unknown else SECURE
        seen[id(rule)][name] = outcome, reported[0] if reported else name
        return reported

    provider = _provider(rules.provider, services, issues)
    with quietly(), patch.object(utils, 'evaluate_item', evaluate_item), \
            patch.object(expander_minimizer, '_expand_wildcard_action', _expand), \
            patch.object(conditions, '_expand_wildcard_action', _expand):
        ProcessingEngine(rules.old).run(provider)
    old = [rule for chosen in rules.old.rules.values() for rule in chosen]
    findings = [provider.services.get(rule.path.split('.')[0], {}).get('findings', {}).get(rule.key) for rule in old]
    return [finding and _verdict(finding, seen[id(rule)]) for rule, finding in zip(old, findings)]


def ask_new(rules, services, issues=()):
    """[verdict of piarun, or None if it has no finding], in the order of the rules."""
    seen, original = {}, AssessmentEngine.evaluate

    def evaluate(engine, account, inventory, chosen):
        findings = original(engine, account, inventory, chosen)
        seen.update({(finding.service, finding.rule_id): finding for finding in findings})
        return findings

    provider = _provider(rules.provider, services, issues)
    with quietly(), patch.object(AssessmentEngine, 'evaluate', evaluate), \
            patch.object(bridge, 'read_ruleset', lambda *_: NewRuleset('', rules.new)):
        bridge.evaluate(provider, RunContext(provider=rules.provider), rules.old, [], [])
    return [_new_verdict(provider.services, seen.get((rule.service, rule.id))) for rule in rules.new]


def _new_verdict(services, finding):
    if finding is None:
        return None
    items = {path_of(item): (item.outcome.value, path_of(item)) for item in finding.items
             if item.outcome is not Outcome.NOT_APPLICABLE}
    return _verdict(services[finding.service]['findings'][finding.rule_id], items)
