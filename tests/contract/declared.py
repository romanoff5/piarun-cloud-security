"""Help for the tests of declared rules: rule files in a folder, collected data as a tree, and findings in short."""
import copy
import datetime
import functools
import json

from piarun.contracts import from_schema_1
from piarun.contracts.paths import item_path
from piarun.engine import AssessmentEngine
from piarun.model import Inventory, Outcome
from piarun.rules import RangeFiles, RuleFolder, RulesetReader
from tests.contract.mapping import report
from tests.contract.model_samples import ACCOUNT
from tests.contract.rule_file_cases import ON, RULE
from tests.fixtures import ROOT


NOW = datetime.datetime(2026, 12, 26, 12, tzinfo=datetime.timezone.utc)
PRODUCT = ROOT / 'ScoutSuite'
EMPTY = report()
EMPTY['collection_status']['issues'] = []


def inventory_of(services, *gaps):
    """What the model says about services that are written as in a report."""
    payload = {**EMPTY, 'services': {name: {**tree, 'findings': {}, 'filters': {}} for name, tree in services.items()}}
    found = from_schema_1(copy.deepcopy(payload)).results.inventory
    return Inventory(found.resources, gaps, found.settings)


def reader_of(folder, files, user_ranges=()):
    """Writes {name: JSON, or a text as it is} and returns a reader for rulesets."""
    for name, content in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content if isinstance(content, str) else json.dumps(content), encoding='utf-8')
    return RulesetReader(RuleFolder([folder]), user_range_files(folder, user_ranges), NOW)


def user_range_files(folder, prefixes=()):
    return RangeFiles(RuleFolder([folder]), {'ip-ranges-from-args': {'prefixes': list(prefixes)}}, NOW)


def ruleset_of(folder, rule, entries=ON, **files):
    """A ruleset with one rule file, "example.json", that differs from RULE as given."""
    content = {**RULE, **rule} if isinstance(rule, dict) else rule
    reader = reader_of(folder, {'findings/example.json': content, **files})
    return reader.read({'rules': {'example.json': list(entries)}}, 'own')


def evaluate(ruleset, inventory, engine=AssessmentEngine()):
    return {found.rule_id: found for found in engine.evaluate(ACCOUNT, inventory, ruleset.rules)}


def paths(finding, outcome):
    return sorted(item_path(item) for item in finding.with_outcome(outcome))


def in_short(finding):
    """The fields that the cases of rule files name."""
    return {'items': paths(finding, Outcome.INSECURE), 'undetermined_items': paths(finding, Outcome.UNKNOWN),
            'checked_items': finding.numbers.checked, 'level': finding.level.value, 'description': finding.text.title,
            'assessment_status': 'incomplete' if finding.lacks_data else None}


def product_reader(provider, kind='findings', now=NOW, folder=None):
    """Reads the rule files of the product, or those of a folder. now: the moment at which the rules judge."""
    files, data = RuleFolder([folder or PRODUCT / 'providers' / provider / 'rules']), RuleFolder([PRODUCT / 'data'])
    ranges = RangeFiles(data, {'ip-ranges-from-args': {'prefixes': []}}, now)
    return files, RulesetReader(files, ranges, now, kind)


@functools.cache
def default_ruleset(provider='aws'):
    files, reader = product_reader(provider)
    return reader.read(files.read('rulesets/default.json'), 'default')
