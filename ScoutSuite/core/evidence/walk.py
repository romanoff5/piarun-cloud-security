"""The walk through the resources for the inherited engine, until ticket 100 removes it."""
from ScoutSuite.core.evidence.policies import evidence_policy_of
from ScoutSuite.core.evidence_report import OUTCOMES, note_checked, observation_of, summary_of
from ScoutSuite.core.run_context import get_current_run_context


def _walk_resources(current, parts, prefix=()):
    """Yield (stable report path, resource dict) for a rule's existing path."""
    if not parts:
        yield '.'.join(prefix), current
        return
    if not isinstance(current, dict):
        return
    key, *remaining = parts
    if key == 'id':
        for resource_id, child in current.items():
            yield from _walk_resources(child, remaining, prefix + (str(resource_id),))
    elif key in current:
        yield from _walk_resources(current[key], remaining, prefix + (key,))


def evaluate_rule_evidence(rule, services, items=()):
    """Evaluate optional status metadata without changing flagged item IDs.

    For the inherited engine, until ticket 100 removes it. With piarun, ScoutSuite/bridge/evidence.py does this.
    """
    policy = evidence_policy_of(rule, items)
    if policy is None:
        return None
    context = get_current_run_context()
    counts, observations = dict.fromkeys(OUTCOMES, 0), []
    for path, resource in _walk_resources(services, policy.path):
        outcome, number = policy.classify(resource, path)
        counts[outcome] += number
        note_checked(context, path, outcome)
        if outcome in ('insecure', 'unknown'):
            observations.append(observation_of(policy.name, resource, services, path, outcome))
    return summary_of(rule, policy.name, counts, observations, context)
