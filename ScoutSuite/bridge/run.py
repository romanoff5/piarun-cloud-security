"""Evaluates the rules of a scan with the engine of piarun. An error ends the evaluation; the other engine never takes over."""
import dataclasses

from piarun.engine import AssessmentEngine, path_of
from ScoutSuite.bridge.collected import plain_services, read_collected
from ScoutSuite.bridge.findings import FindingWriter
from ScoutSuite.bridge.gaps import WHOLE_ACCOUNT, issues_before_rules
from ScoutSuite.bridge.rules import read_ruleset
from ScoutSuite.core.item_identity import item_key


def evaluate(provider, context, ruleset, ip_ranges, errors):
    """Puts the findings into provider.services. errors: what was logged before the ruleset was read."""
    rules = read_ruleset(ruleset, ip_ranges)
    services = plain_services(provider)
    account, collected = read_collected(provider, services, issues_before_rules(provider, context, errors))
    without_service = rules.gaps(account)
    for gap in without_service:
        context.record_collection_issue(gap.status.value, WHOLE_ACCOUNT, gap.reason)
    inventory = dataclasses.replace(collected, gaps=(*collected.gaps, *without_service))
    engine = AssessmentEngine(lambda item, _: item_key(services, path_of(item)))
    selected = [rule for rule in rules.rules if rule.service in provider.service_list]
    FindingWriter(provider, ruleset, inventory, context).write(account, engine.evaluate(account, inventory, selected))
