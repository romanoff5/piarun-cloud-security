"""A report of the scanner with the findings of the new engine, so that both engines answer the same cases."""
import functools

from piarun.contracts import from_schema_1
from piarun.contracts.paths import item_path
from piarun.engine import AssessmentEngine
from piarun.model import Inventory, Outcome
from tests.contract.declared import paths, product_reader


NEW = 'new engine'
OWN_RESULT = 'RuleEvidenceUnknown'  # The inherited engine writes its unknown items among the gaps of the collection.


@functools.cache
def default_ruleset(provider='aws'):
    files, reader = product_reader(provider)
    return reader.read(files.read('rulesets/default.json'), 'default')


def assess(results, engine=AssessmentEngine()):
    """The findings of the default ruleset for what a report has collected."""
    collected = from_schema_1(results).results
    gaps = tuple(gap for gap in collected.inventory.gaps if gap.reason != OWN_RESULT)
    inventory = Inventory(collected.inventory.resources, gaps, collected.inventory.settings)
    return engine.evaluate(collected.account, inventory, default_ruleset(results['provider_code']).rules)


def written(finding):
    """The fields of a finding that the cases read."""
    unknown = [{'resource_path': item_path(item), 'outcome': 'unknown'} for item in finding.with_outcome(Outcome.UNKNOWN)]
    status = {'incomplete': 'incomplete', 'not_applicable': 'not_applicable'}.get(finding.status.value)
    return {'level': finding.level.value, 'items': paths(finding, Outcome.INSECURE), 'flagged_items': len(finding.flagged),
            'checked_items': finding.numbers.checked, 'assessment_status': status, 'evaluation_summary': {
                'observations': unknown, 'assessment_status': 'incomplete' if finding.lacks_data else 'evaluated'}}


def with_new_findings(results):
    found = {}
    for finding in assess(results):
        found.setdefault(finding.service, {})[finding.rule_id] = written(finding)
    return {**results, 'services': {name: data and {**data, 'findings': found.get(name, {})}
                                    for name, data in results['services'].items()}}
