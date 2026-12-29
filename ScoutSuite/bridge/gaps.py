"""What the collection missed, as issues of results schema 1, before a rule runs.

A name that is no service of the provider stands for the whole account. So no gap gets lost because of its name.
"""
import json

from piarun.rules.declared import NOT_COLLECTED, NOT_EVALUATED
from ScoutSuite.core.earlier_run import RULE_EVALUATION_REASON_CODES


WHOLE_ACCOUNT = 'assessment'
UNCLASSIFIED = 'UnclassifiedError'
# Gaps that rules of an earlier run have recorded. This run evaluates its rules again.
OF_RULES = RULE_EVALUATION_REASON_CODES | {NOT_COLLECTED, NOT_EVALUATED}


def _known_services(provider):
    if provider.provider_code == 'aws':
        from ScoutSuite.bridge.aws_catalogue import services  # Only here, because it loads the SDK.
        known = set(services())
    else:
        with open(provider.metadata_path, encoding='utf-8') as file:
            known = {service for group in json.load(file).values() for service in group}
    return known | set(provider.service_list)


def _scopes(name, provider, known):
    """Services that a gap concerns. Collectors use the name of the SDK, and one SDK service can fill several services."""
    names = {getattr(provider, 'COLLECTION_SCOPE_ALIASES', {}).get(name, name)}
    if provider.provider_code == 'aws':
        from ScoutSuite.bridge.aws_catalogue import services_of
        names = services_of(*names)
    return sorted(names) if names <= known else [WHOLE_ACCOUNT]


def issues_before_rules(provider, context, errors):
    """Recorded gaps, those of a saved report, and every logged error that no gap explains."""
    known = _known_services(provider)
    saved = getattr(provider, 'collection_status', None)  # Only a saved report has it before the rules run.
    recorded = [*context.collection_issues, *((saved.get('issues') or []) if isinstance(saved, dict) else [])]
    # Older reports have gaps without a reason. They stay gaps.
    whole = [{'status': 'partial', 'scope': WHOLE_ACCOUNT, 'reason_code': UNCLASSIFIED,
              **{name: value for name, value in issue.items() if value}} for issue in recorded]
    found = [{**issue, 'scope': scope} for issue in whole if issue['reason_code'] not in OF_RULES
             for scope in _scopes(issue['scope'], provider, known)]
    explained = {issue['scope'] for issue in found}
    unexplained = {scope for error in errors for scope in _scopes(error.get('service') or WHOLE_ACCOUNT, provider, known)}
    return found + [{'status': 'partial', 'scope': scope, 'reason_code': UNCLASSIFIED}
                    for scope in sorted(unexplained - explained)]
