"""What the report says about the evidence of a rule, for both engines: observations, summary, gaps and checked resources."""
from ScoutSuite.core.evidence.owners import FACTS
from ScoutSuite.core.finding_cards import build_observation_checks, resource_identity


OUTCOMES = ('secure', 'insecure', 'unknown', 'not_applicable')


def _p5b_facts(resource, service):
    """Only approved simple values; never copy arbitrary source objects or secrets."""
    if not isinstance(resource, dict):
        return {}
    result = {}
    for field in FACTS.get(service, ()):
        value = resource.get(field)
        if type(value) in (str, bool, int, float) or (
                isinstance(value, list) and all(type(item) is str for item in value)):
            result[field] = value
    return result


def _place_of(path):
    """(service, Region) of the *evaluated* resource. More precise than a global issue for all AWS Regions."""
    service, *rest = path.split('.', 3)
    return service, rest[1] if len(rest) > 1 and rest[0] == 'regions' else 'global'


def note_checked(context, path, outcome):
    if context is not None and context.provider == 'aws':
        context.record_evidence_observation(*_place_of(path), path, outcome)


def observation_of(policy, resource, services, path, outcome):
    """What the report says about one insecure or unknown resource."""
    return {
        'resource_path': path,
        'outcome': outcome,
        'evidence_policy': policy,
        'observed_attributes': _p5b_facts(resource, path.split('.')[0]),
        'resource_identity': resource_identity(resource, path),
        'predicate_checks': build_observation_checks(policy, resource, services, path, outcome),
    }


def _assessment_status(counts):
    if counts['unknown']:
        return 'incomplete'
    # No applicable resources, not a compliance pass.
    return 'evaluated' if counts['secure'] + counts['insecure'] else 'not_applicable'


def summary_of(rule, policy, counts, observations, context):
    """The evidence of a rule as the report has it. Every unknown resource is a gap of its actual Region."""
    unknown_paths = [seen['resource_path'] for seen in observations if seen['outcome'] == 'unknown']
    if context is not None:
        for path in unknown_paths:
            context.record_collection_issue(
                'partial', rule.path.split('.')[0], 'RuleEvidenceUnknown', region=_place_of(path)[1])
    return {
        'version': 1,
        'policy': policy,
        'assessment_status': _assessment_status(counts),
        'counts': counts,
        'unknown_resources': unknown_paths,
        'observations': observations,
        'evaluated_resources': counts['secure'] + counts['insecure'],
        'compliance_verified': False,
    }
