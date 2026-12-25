"""Words of rule files, rulesets and conditions, as docs/pci/RULE-FORMAT.md lists them, and a reader that finds others."""
import re

from tests.contract.operator_cases import OPERATOR_CASES

OPERATORS = frozenset(case.operator for case in OPERATOR_CASES)
GROUPS = ('and', 'or', 'not')
TEXT, TEXTS, LIST, OBJECT = 'str', 'texts', 'list', 'dict'
RULE_REQUIRED = {'description': TEXT, 'dashboard_name': TEXT, 'path': TEXT, 'conditions': LIST}
RULE_OPTIONAL = {
    'rationale': TEXT, 'remediation': TEXT, 'references': TEXTS, 'compliance': LIST, 'key': TEXT, 'keys': TEXTS,
    'arg_names': TEXTS,
    'display_path': TEXT, 'id_suffix': TEXT, 'class_suffix': TEXT, 'evidence_policy': TEXT, 'evidence': OBJECT,
    'finding_category': TEXT, 'policy_requirement': TEXT}
RULESET_FIELDS = {'about', 'rules', 'schema_version', 'profile_id', 'profile_version', 'policy_thresholds',
                  'source_default_ruleset', 'sources', 'benchmark', 'control_mappings'}
ENTRY_FIELDS = {'enabled', 'level', 'args', 'comment', 'scored', 'score', 'versions'}
LEVELS = {'danger', 'warning', 'review', None}
MACROS = ('_ARG_', '_INCLUDE_(', '_GET_VALUE_AT_(', '_IP_RANGES_FROM_FILE_(', '_ACCOUNT_ID_', '_STRIPDOTS_(', '_LIST_(')
MACRO = re.compile(r'_[A-Z][A-Z_]*_\(')


def _has_type(value, kind):
    return all(isinstance(item, str) for item in value) if kind == TEXTS else type(value).__name__ == kind


def _texts(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        yield from (text for item in value.items() for part in item for text in _texts(part))
    elif isinstance(value, list):
        yield from (text for part in value for text in _texts(part))


def condition_problems(condition):
    """What the document does not explain in a condition."""
    if not condition:
        return
    first = condition[0]
    if first in GROUPS:
        if first == 'not' and len(condition) != 2:
            yield '"not" takes one condition'
        for part in condition[1:]:
            yield from condition_problems(part)
    elif len(condition) != 3:
        yield f'a condition has a path, an operator and a value: {condition}'
    elif not first.startswith('_INCLUDE_(') and not condition[1].startswith('_ARG_') and condition[1] not in OPERATORS:
        yield f'unknown operator {condition[1]}'


def rule_problems(rule):
    fields = {**RULE_REQUIRED, **RULE_OPTIONAL}
    yield from (f'{name} is missing' for name in RULE_REQUIRED if name not in rule)
    for name, value in rule.items():
        if name not in fields:
            yield f'unknown field {name}'
        elif not _has_type(value, fields[name]):
            yield f'{name} is not a {fields[name]}'
    yield from condition_problems(rule.get('conditions'))
    yield from macro_problems(rule.get('conditions'))


def macro_problems(value):
    names = {name for text in _texts(value) for name in MACRO.findall(text)}
    yield from (f'unknown macro {name}' for name in sorted(names - set(MACROS)))


def ruleset_problems(ruleset, rules):
    """rules: names of the rule files that the provider has."""
    yield from (f'unknown field {name}' for name in ruleset if name not in RULESET_FIELDS)
    for name, entries in ruleset.get('rules', {}).items():
        if name not in rules:
            yield f'no rule file {name}'
        for entry in entries:
            yield from (f'{name}: unknown field {field}' for field in entry if field not in ENTRY_FIELDS)
            if entry.get('level') not in LEVELS:
                yield f'{name}: unknown level {entry["level"]}'
        yield from macro_problems(entries)
