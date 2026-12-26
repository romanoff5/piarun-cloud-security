"""Rulesets: which rule files are evaluated, with which arguments and level."""
from __future__ import annotations

from collections.abc import Iterator, Mapping
import dataclasses
import datetime
from typing import Any

from piarun.model import Gap, GapStatus, Level, Place, RuleText, freeze
from piarun.rules.conditions import ConditionReader
from piarun.rules.contract import Rule
from piarun.rules.declared import NOT_EVALUATED, DeclaredRule, UnreadableRule
from piarun.rules.fields import REQUIRED, RULESET_FIELDS, wrong_fields
from piarun.rules.files import RuleError, RuleFolder
from piarun.rules.macros import rule_id, with_arguments
from piarun.rules.paths import read_plain_path, read_text
from piarun.rules.ranges import RangeFiles


UNRATED = Level.DANGER  # An entry without a level must not look harmless.


@dataclasses.dataclass(frozen=True, slots=True)
class Problem:
    """Something in a file that the user should know. rule: ID of a rule that is not evaluated and has no known service."""

    file: str
    message: str
    rule: str = ''


@dataclasses.dataclass(frozen=True, slots=True)
class Ruleset:
    """rules: what to evaluate, with unreadable ones, whose findings are incomplete. problems: messages for the user."""

    about: str
    rules: tuple[Rule, ...]
    problems: tuple[Problem, ...] = ()

    def gaps(self, account: Place) -> tuple[Gap, ...]:
        """For the inventory: rules that cannot even have a finding, because nobody knows their service."""
        return tuple(Gap(account, GapStatus.FAILED, NOT_EVALUATED, problem.rule) for problem in self.problems if problem.rule)


class RulesetReader:
    """files: rule files of one provider. ranges: lists of addresses, with those of the user. now: the time of the scan.

    kind: the folder with the rules of a ruleset, "findings" or "filters".
    """

    def __init__(self, files: RuleFolder, ranges: RangeFiles, now: datetime.datetime, kind: str = 'findings') -> None:
        self._files, self._ranges, self._now, self._kind = files, ranges, now, kind
        self._rules: list[Rule] = []
        self._problems: list[Problem] = []
        self._names: set[tuple[str, str]] = set()

    def read(self, content: Any, name: str) -> Ruleset:
        """content: the JSON of a ruleset. Raises RuleError only if there is nothing in it that could be a ruleset."""
        if not isinstance(content, dict) or not isinstance(content.get('rules'), dict):
            raise RuleError(name, 'has no rules')
        self._rules, self._problems, self._names = [], [], set()
        for field, entries in [*content['rules'].items(), *self._misplaced(content, name)]:
            for entry in entries if isinstance(entries, list) else [None]:
                self._entry(field, entry, name)
        about = content.get('about')
        return Ruleset(about if isinstance(about, str) else '', tuple(self._rules), tuple(self._problems))

    def _misplaced(self, content: Mapping[str, Any], name: str) -> Iterator[tuple[str, Any]]:
        """Rules beside "rules" were meant to be evaluated. So they are reported and not evaluated."""
        for field, value in content.items():
            if field in RULESET_FIELDS:
                continue
            self._problems.append(Problem(name, f'unknown field {ascii(field[:80])}'))
            if field.endswith('.json') and isinstance(value, list):
                yield field, [{**entry, 'misplaced': True} for entry in value if isinstance(entry, dict)]

    def _entry(self, field: str, entry: Any, ruleset: str) -> None:
        if not isinstance(entry, dict):
            self._unreadable(field, {}, RuleError(ruleset, f'an entry of {ascii(field[:80])} is no object'), None)
            return
        if entry.get('enabled') is False:
            return
        rule = None
        file = f'{self._kind}/{field}'
        try:
            if entry.get('misplaced'):
                raise RuleError(ruleset, f'{ascii(field[:80])} is outside of "rules"')
            arguments = entry.get('args') or []
            if not isinstance(arguments, list):
                raise RuleError(ruleset, f'the arguments of {ascii(field[:80])} are no list')
            rule = with_arguments(self._files.read(file), arguments, file)
            self._add(self._declared(rule, field, entry, arguments))
        except RuleError as error:
            self._unreadable(field, entry, error, rule)

    def _level(self, entry: Mapping[str, Any], file: str) -> Level:
        try:
            return Level(entry.get('level'))
        except ValueError:
            self._problems.append(Problem(file, f'an entry without a known level counts as {UNRATED.value}'))
            return UNRATED

    def _declared(self, rule: Any, field: str, entry: Mapping[str, Any], arguments: list[Any]) -> DeclaredRule:
        file = f'{self._kind}/{field}'
        if not isinstance(rule, dict):
            raise RuleError(file, 'is no object')
        wrong = wrong_fields(rule)
        if missing := [name for name in REQUIRED if name not in rule or name in wrong]:
            raise RuleError(file, f'needs {" and ".join(missing)}')
        rule = {name: value for name, value in rule.items() if name not in wrong}
        reader = ConditionReader(self._files, self._ranges, arguments)
        condition = reader.read(rule['conditions'], file)
        messages = [*wrong.values(), *dict.fromkeys(reader.messages)]
        self._problems += [Problem(file, message) for message in messages]
        marked = rule.get('id_suffix') or rule.get('class_suffix')
        return DeclaredRule(
            _name(rule, field), self._level(entry, file), _text(rule), read_plain_path(rule['path'], file), condition,
            self._now, read_text(marked, file) if marked else None, freeze(rule, file), next(iter(wrong.values()), ''),
            field, freeze(arguments, file))

    def _add(self, rule: DeclaredRule | UnreadableRule) -> None:
        """A second rule with an ID that is taken gets a number, because otherwise one of the two results would be lost."""
        number, name = 1, rule.id
        while (rule.service, name) in self._names:
            number += 1
            name = f'{rule.id}-{number}'
        if number > 1:
            self._problems.append(Problem(rule.id, f'two rules have this ID; one of them is now {name}'))
            rule = dataclasses.replace(rule, id=name)
        self._names.add((rule.service, name))
        self._rules.append(rule)

    def _unreadable(self, field: str, entry: Mapping[str, Any], error: RuleError, rule: Any) -> None:
        """The report has to show that this rule was not evaluated."""
        name, path = _name(rule, field), rule.get('path') if isinstance(rule, dict) else self._path(field)
        service = path.split('.')[0] if isinstance(path, str) else ''
        self._problems.append(Problem(error.file, error.problem, '' if service else name))
        if service:
            title = rule.get('description') if isinstance(rule, dict) else None
            text = RuleText(title if isinstance(title, str) and title else name)
            self._add(UnreadableRule(name, service, self._level(entry, error.file), text))

    def _path(self, field: str) -> Any:
        try:
            rule = self._files.read(f'{self._kind}/{field}')
        except RuleError:
            return None
        return rule.get('path') if isinstance(rule, dict) else None


def _name(rule: Any, field: str) -> str:
    key = rule.get('key') if isinstance(rule, dict) else None
    return (rule_id(key) if isinstance(key, str) else '') or field.removesuffix('.json')


def _text(rule: Mapping[str, Any]) -> RuleText:
    return RuleText(rule['description'], rule.get('rationale', ''), rule.get('remediation', ''),
                    tuple(rule.get('references', ())))
