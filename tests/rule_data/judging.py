"""What the engine says about collected data, asked over the bridge as in a scan."""
import collections
import contextlib
import copy
import logging
from types import SimpleNamespace
from unittest.mock import patch

import ScoutSuite
from piarun.engine import AssessmentEngine, path_of
from piarun.model import Outcome
from ScoutSuite.bridge import run as bridge
from ScoutSuite.core.run_context import RunContext
from ScoutSuite.providers.aws.provider import AWSProvider
from tests.contract.canonical import status_of
from tests.contract.declared import PRODUCT
from tests.rule_data.rule_files import ACCOUNT


INSECURE, SECURE, UNKNOWN = 'insecure', 'secure', 'unknown'
# items: {path in the report: outcome}
Verdict = collections.namedtuple('Verdict', 'level status lacks_data items')


def refused(service):
    return [{'status': 'denied', 'scope': service, 'reason_code': 'AccessDenied'}]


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


def provider_of(code, services, issues):
    return SimpleNamespace(
        provider_code=code, account_id=ACCOUNT, services=copy.deepcopy(services), service_list=list(services),
        partition='aws' if code == 'aws' else None, metadata_path=PRODUCT / 'providers' / code / 'metadata.json',
        COLLECTION_SCOPE_ALIASES=AWSProvider.COLLECTION_SCOPE_ALIASES if code == 'aws' else {},
        collection_status={'issues': list(issues)})


def ruleset_of(rules):
    """Rules that no file names together, as a scan would have them."""
    return SimpleNamespace(rules=rules.rules, gaps=lambda account: (), report_problems=lambda: None)


@contextlib.contextmanager
def seen_by_the_engine():
    """{(service, rule ID): finding of the engine} for everything that is evaluated inside."""
    seen, original = {}, AssessmentEngine.evaluate

    def evaluate(engine, account, inventory, chosen):
        findings = original(engine, account, inventory, chosen)
        seen.update({(finding.service, finding.rule_id): finding for finding in findings})
        return findings

    with patch.object(AssessmentEngine, 'evaluate', evaluate):
        yield seen


def outcomes_of(finding):
    """{path in the report: outcome}"""
    return {path_of(item): item.outcome.value for item in finding.items if item.outcome is not Outcome.NOT_APPLICABLE}


def ask(rules, services, issues=()):
    """[verdict, or None if the rule has no finding], in the order of the rules."""
    provider = provider_of(rules.provider, services, issues)
    with quietly(), seen_by_the_engine() as seen:
        bridge.evaluate(provider, RunContext(provider=rules.provider), ruleset_of(rules))
    return [_verdict(provider.services, seen.get((rule.service, rule.id))) for rule in rules.rules]


def _verdict(services, finding):
    if finding is None:
        return None
    written = services[finding.service]['findings'][finding.rule_id]
    return Verdict(written['level'], status_of(written), written.get('assessment_status') == 'incomplete',
                   outcomes_of(finding))
