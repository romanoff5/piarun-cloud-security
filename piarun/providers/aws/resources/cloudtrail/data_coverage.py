"""Whether the selectors of a trail record every data event of Amazon S3 or of AWS Lambda.

A trail records an event that matches any of its selectors, so one for reading and one for writing are complete together.
https://docs.aws.amazon.com/awscloudtrail/latest/APIReference/API_PutEventSelectors.html
"""
SERVICES = {'AWS::S3::Object': 's3', 'AWS::Lambda::Function': 'lambda'}
PARTITIONS = ('aws', 'aws-us-gov', 'aws-cn')
READING, WRITING = 'reading', 'writing'
BOTH = frozenset({READING, WRITING})
NOTHING = frozenset()
_BASIC = {None: BOTH, 'All': BOTH, 'ReadOnly': frozenset({READING}), 'WriteOnly': frozenset({WRITING})}
_ADVANCED = {'true': READING, 'false': WRITING}
# Any other field leaves events out, for example eventName, and so may one that AWS adds later.
_FIELDS_WITHOUT_LIMIT = ('eventCategory', 'resources.type', 'readOnly', 'resources.ARN')
_ARN_PREFIX = {'s3': ':s3:::', 'lambda': ':lambda:'}


def selector_values(selector, field, operator):
    values = []
    for item in selector.get('FieldSelectors', []):
        if item.get('Field') == field:
            values.extend(item.get(operator, []) or [])
    return values


def records_every_data_event(trail):
    """Whether it does so for at least one of the two services. Selectors that name single calls never count."""
    basic, advanced = trail.get('EventSelectors') or [], trail.get('AdvancedEventSelectors') or []
    for kind, service in SERVICES.items():
        recorded = [_recorded_by_basic(selector, kind, service) for selector in basic]
        recorded += [_recorded_by_advanced(selector, kind, service) for selector in advanced]
        if BOTH <= NOTHING.union(*recorded):
            return True
    return False


def _recorded_by_basic(selector, kind, service):
    """What this selector records for every bucket or function: reading, writing, both or nothing."""
    everything = {f'arn:{partition}:{service}' for partition in PARTITIONS}
    for resource in selector.get('DataResources') or []:
        if resource.get('Type') == kind and everything & set(resource.get('Values') or []):
            return _BASIC.get(selector.get('ReadWriteType'), NOTHING)
    return NOTHING


def _recorded_by_advanced(selector, kind, service):
    """The same for an advanced selector."""
    fields = selector.get('FieldSelectors') or []
    if ('Data' not in selector_values(selector, 'eventCategory', 'Equals')
            or kind not in selector_values(selector, 'resources.type', 'Equals')
            or any(item.get('Field') not in _FIELDS_WITHOUT_LIMIT for item in fields)
            or not all(_is_every_arn(item, service) for item in fields if item.get('Field') == 'resources.ARN')):
        return NOTHING
    if not any(item.get('Field') == 'readOnly' for item in fields):
        return BOTH
    return frozenset(_ADVANCED[value] for value in selector_values(selector, 'readOnly', 'Equals') if value in _ADVANCED)


def _is_every_arn(item, service):
    """Whether the ARNs may begin like every one of the service, and none is excluded."""
    everything = {f'arn:{partition}{_ARN_PREFIX[service]}' for partition in PARTITIONS}
    excluded = any(item.get(operator) for operator in ('NotEquals', 'NotStartsWith', 'NotEndsWith'))
    return not excluded and bool(everything & set(item.get('StartsWith') or []))
