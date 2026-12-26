"""Single conditions for modules of the scanner that ask one outside of a ruleset."""
import datetime

from piarun.contracts import from_schema_1, to_schema_1
from piarun.engine import AssessmentEngine
from piarun.model import Level, Outcome, Place, Results, Run, RuleText, freeze
from piarun.rules import DeclaredRule, RangeFiles, RuleFolder
from piarun.rules.answers import Truth
from piarun.rules.conditions import ConditionReader
from piarun.rules.operators import ask
from piarun.rules.paths import read_plain_path


def is_met(value, operator, expected):
    """Whether an operator says yes. A value that nobody can judge is no yes."""
    return ask(operator, freeze(value), expected, datetime.datetime.now(datetime.timezone.utc)).truth is Truth.MET


def judged(services, path, conditions):
    """The finding of a rule with this path and these conditions. Conditions name no other file."""
    now, nothing = datetime.datetime.now(datetime.timezone.utc), RuleFolder([])
    condition = ConditionReader(nothing, RangeFiles(nothing, {}, now), []).read(conditions, 'conditions')
    rule = DeclaredRule('condition', Level.REVIEW, RuleText('condition'), read_plain_path(path, 'path'), condition, now)
    account = Place('aws', '')
    report = {**to_schema_1(Results(account, Run('', '', ''))), 'services': services}
    finding, = AssessmentEngine().evaluate(account, from_schema_1(report).results.inventory, [rule])
    return finding


def is_flagged(services, path, conditions):
    """Whether a rule with this path and these conditions flags anything in the services."""
    return bool(judged(services, path, conditions).with_outcome(Outcome.INSECURE))
