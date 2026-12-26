"""Evaluates the rules of a scan with the engine of piarun. An error ends the evaluation."""
import dataclasses

from piarun.engine import AssessmentEngine, path_of
from piarun.model import Outcome
from ScoutSuite.bridge.collected import plain_services, read_collected
from ScoutSuite.bridge.findings import FindingWriter
from ScoutSuite.bridge.gaps import WHOLE_ACCOUNT, issues_before_rules
from ScoutSuite.bridge.rulesets import Ruleset, as_the_scanner_sees_it
from ScoutSuite.core.item_identity import item_key


def evaluate(provider, context, ruleset):
    """Puts the findings into provider.services. context: has the gaps of the collection, and gets those of the rules."""
    issues = issues_before_rules(provider, context, list(context.errors))
    ruleset.report_problems()
    services = plain_services(provider)
    account, collected = read_collected(provider, services, issues)
    without_service = ruleset.gaps(account)
    for gap in without_service:
        context.record_collection_issue(gap.status.value, WHOLE_ACCOUNT, gap.reason)
    inventory = dataclasses.replace(collected, gaps=(*collected.gaps, *without_service))
    engine = AssessmentEngine(lambda item, _: item_key(services, path_of(item)))
    selected = [rule for rule in ruleset.rules if rule.service in provider.service_list]
    FindingWriter(provider, ruleset, inventory, context).write(account, engine.evaluate(account, inventory, selected))


def add_filters(provider):
    """Display filters: lists of resources for the reader of a report. They judge nothing, so they have no status."""
    for data in provider.services.values():
        data['filters'] = {}
    ruleset = Ruleset(provider.provider_code, 'filters.json', kind='filters')
    selected = {(rule.service, rule.id): rule for rule in ruleset.rules if rule.service in provider.service_list}
    if not selected:
        return
    account, inventory = read_collected(provider, plain_services(provider), [])
    for found in AssessmentEngine().evaluate(account, inventory, list(selected.values())):
        rule = as_the_scanner_sees_it(selected[found.service, found.rule_id])
        items = [path_of(item) for item in found.with_outcome(Outcome.INSECURE)]
        provider.services[found.service]['filters'][found.rule_id] = {
            'description': rule.description, 'path': rule.path, 'level': '',
            **{name: getattr(rule, name) for name in ('id_suffix', 'class_suffix', 'display_path') if hasattr(rule, name)},
            'items': items, 'dashboard_name': rule.dashboard_name, 'checked_items': found.numbers.checked,
            'flagged_items': len(items), 'service': rule.service,
            **{name: getattr(rule, name, None) for name in ('rationale', 'remediation', 'compliance', 'references')}}
