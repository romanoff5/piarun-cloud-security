"""Tell "the condition is not met" from "nobody can say", for items that a rule did not flag.

A comparison without a value decides nothing. Reading it as "not met" would report missing data as secure.
"""
from ScoutSuite.core.condition_values import resolve_condition
from ScoutSuite.core.conditions import pass_condition
from ScoutSuite.core.run_context import get_current_run_context


# These ask whether something is there, so an absent value is an answer.
ABOUT_ABSENCE = frozenset({'empty', 'notEmpty', 'null', 'notNull'})
BOOLEAN = frozenset({'true', 'false', 'notTrue'})
ABSENT = (None, 'None')


def decide(value, operator, expected):
    """True, False, or None if the value is absent or unusable. A condition that is met stays met."""
    try:
        if pass_condition(value, operator, expected):
            return True
    except Exception:  # Every operator raises its own errors for a value of the wrong type.
        return None
    if operator in BOOLEAN:
        return False if str(value).lower() in ('true', 'false') else None
    asks_for_absence = operator in ABOUT_ABSENCE or (operator in ('equal', 'notEqual') and expected in ABSENT)
    return None if value is None and not asks_for_absence else False


def evaluate(services, path, conditions):
    """Three-valued result of a condition list: one failed part decides "and", one met part decides "or"."""
    if not conditions:
        return True
    operator, unknown, deciding = conditions[0], False, conditions[0] == 'or'
    for condition in conditions[1:]:
        if condition[0] in ('and', 'or'):
            result = evaluate(services, path, condition)
        else:
            result = decide(*resolve_condition(services, path, condition))
        if result is deciding:
            return deciding
        unknown = unknown or result is None
    return None if unknown else operator == 'and'


def note_undetermined(rule, services, path):
    """Remember an item that was not flagged although its data does not allow a decision."""
    if getattr(rule, 'undetermined_items', None) is not None and evaluate(services, path, rule.conditions) is None:
        rule.undetermined_items.append('.'.join(str(part) for part in path))


def apply_evidence(rule, finding, evidence):
    """Add the summary of an evidence policy to a finding. Without a policy, undetermined items make it incomplete."""
    if evidence is not None:
        finding['evaluation_summary'] = evidence
        if evidence['assessment_status'] in ('incomplete', 'not_applicable'):
            finding['assessment_status'] = evidence['assessment_status']
    elif rule.undetermined_items:
        finding['assessment_status'] = 'incomplete'
        finding['undetermined_items'] = rule.undetermined_items
        _record_gaps(finding['undetermined_items'])


def _record_gaps(items):
    context = get_current_run_context()
    if context is None:
        return
    for parts in (item.split('.') for item in items):
        region = parts[2] if len(parts) > 2 and parts[1] == 'regions' else None
        context.record_collection_issue('partial', parts[0], 'RuleEvidenceUnknown', region=region)
