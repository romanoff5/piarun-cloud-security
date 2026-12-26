"""From a collected field to an outcome, for the classifiers of several services."""


def _secret_detection_status(resource, field):
    if not isinstance(resource, dict):
        return 'unknown'
    return {'detected': 'insecure', 'none': 'secure', 'no_user_data': 'not_applicable',
            'no_variables': 'not_applicable'}.get(resource.get(field), 'unknown')


# P2 configuration-only evidence policies. Do not promote an observed baseline
# setting to verified compliance with customer-specific controls.
def _classify_p2(resource, field, bad, good, not_applicable=()):
    if not isinstance(resource, dict):
        return 'unknown'
    value = resource.get(field)
    if value in bad:
        return 'insecure'
    if value in good:
        return 'secure'
    if value in not_applicable:
        return 'not_applicable'
    return 'unknown'


# P3-A classifiers: bounded AWS observations, not penetration-test proof,
# full Kubernetes RBAC enumeration or verified backup recovery objectives.
def _p3a_status(resource, field, bad, good=(), na=()):
    if not isinstance(resource, dict):
        return 'unknown'
    value = resource.get(field)
    if value in bad:
        return 'insecure'
    if value in good:
        return 'secure'
    if value in na:
        return 'not_applicable'
    return 'unknown'


def _classify_p3b(resource, field, bad, good, not_applicable='not_applicable'):
    if not isinstance(resource, dict):
        return 'unknown'
    value = resource.get(field)
    if value == bad:
        return 'insecure'
    if value == good:
        return 'secure'
    if value == not_applicable:
        return 'not_applicable'
    return 'unknown'


def _p4a_state(resource, field, bad, good, na=()):
    if not isinstance(resource, dict):
        return 'unknown'
    status = resource.get(field)
    if status in bad:
        return 'insecure'
    if status in good:
        return 'secure'
    if status in na:
        return 'not_applicable'
    return 'unknown'


def _p5d_state(resource, field, *, review=False):
    if not isinstance(resource, dict):
        return 'unknown'
    value = resource.get(field)
    if value == ('review' if review else 'candidate'):
        return 'insecure'
    if value == 'not_applicable':
        return 'not_applicable'
    return 'unknown'


def by_rule_file(rule, service, files, classify):
    """The classifier of a policy that several rule files share, instead of a guess from unrelated fields of a resource.

    files: {rule file: (collection in a Region, or None for the Region itself, field)}
    """
    binding = files.get(getattr(rule, 'filename', None))
    if binding is None:
        raise ValueError('Unexpected scoped rule evidence filename')
    kind, field = binding
    if rule.path != service + '.regions.id' + ('.' + kind + '.id' if kind else ''):
        raise ValueError('Unexpected rule evidence path')
    return lambda resource: classify(resource, field)
