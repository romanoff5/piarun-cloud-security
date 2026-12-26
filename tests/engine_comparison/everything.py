"""All comparisons of one provider, with the numbers of ticket 95."""
import collections
import contextlib
import dataclasses
from unittest.mock import patch

from piarun.rules import decisions
from piarun.rules.answers import Truth
from tests.engine_comparison.accounts import SCANS, collected, variants
from tests.engine_comparison.generated import MANY, questions
from tests.engine_comparison.judging import INSECURE, SECURE, ask_new, ask_today
from tests.engine_comparison.rule_by_rule import compare, judge_rule
from tests.engine_comparison.rule_files import all_rules
from tests.engine_comparison.rulesets import compare_rulesets


@dataclasses.dataclass
class Result:
    """agreed: {rule: outcomes that both engines gave to the same item}. conditions: {condition: answers of piarun}."""

    rules: object
    differences: list = dataclasses.field(default_factory=list)
    agreed: dict = dataclasses.field(default_factory=lambda: collections.defaultdict(set))
    conditions: dict = dataclasses.field(default_factory=lambda: collections.defaultdict(set))
    cases: int = 0
    rulesets: int = 0

    def add(self, name, judged):
        found, agreed = compare(name, judged)
        self.differences += found
        self.agreed[name] |= agreed

    def decided_alike(self):
        """Rules that both engines called secure and insecure for the same data. Without data, a rule is no match."""
        return [name for name in self.rules.names if {SECURE, INSECURE} <= self.agreed[name]]

    def open_conditions(self):
        """(number of conditions, those that were not both met and not met). A long included file counts once."""
        wanted = {_key(question, many) for rule in self.rules.new for asked in [[*questions(rule.condition)]]
                  for many in [len(asked) > MANY] for question, _ in asked}
        shared = collections.defaultdict(set)
        for question, answers in self.conditions.items():
            shared[_key(question, True)] |= answers
            shared[_key(question, False)] |= answers
        return len(wanted), [key for key in wanted if not {Truth.MET, Truth.NOT_MET} <= shared[key]]


def _key(question, many):
    return question.operator, question.expected, question.path.parts[-2:] if many else question.path


@contextlib.contextmanager
def _answers_kept(kept):
    original = decisions._answer

    def answer(question, item, now):
        found = original(question, item, now)
        kept[question].add(found.truth)
        return found

    with patch.object(decisions, '_answer', answer):
        yield


def _accounts(result):
    """Rules with an ID that another entry has too are left out here, because one result has only one place for them."""
    rules = result.rules
    single = [position for position, name in enumerate(rules.names) if not name.endswith(')')]
    for account in SCANS.get(rules.provider, ()):
        services, issues = collected(rules.provider, account)
        here = rules.only(*(position for position in single if rules.new[position].service in services))
        for variant, data in variants(services).items():
            result.cases += 1
            verdicts = zip(here.names, ask_today(here, data, issues), ask_new(here, data, issues), strict=True)
            for name, old, new in verdicts:
                result.add(name, [(f'{account}, {variant}', old, new)])


def compare_provider(provider, wrong_types=False):
    result, tried = Result(all_rules(provider)), set()
    with _answers_kept(result.conditions):
        for position, name in enumerate(result.rules.names):
            number, judged = judge_rule(result.rules.only(position), name, tried, wrong_types)
            result.cases += number
            result.add(name, judged)
        _accounts(result)
    result.rulesets, found = compare_rulesets(provider)
    result.differences += found
    return result
