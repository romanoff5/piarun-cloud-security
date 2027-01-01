"""Which management events a trail records, according to its selectors.

https://docs.aws.amazon.com/awscloudtrail/latest/userguide/logging-management-events-with-cloudtrail.html
"""
from piarun.providers.aws.resources.cloudtrail.data_coverage import BOTH, NOTHING, READING, selector_values, WRITING

CHANGES = frozenset({WRITING})
_BASIC = {None: BOTH, 'All': BOTH, 'ReadOnly': frozenset({READING}), 'WriteOnly': CHANGES}
_ADVANCED = {'true': READING, 'false': WRITING}


def _recorded_by_basic(selector, source):
    if selector.get('IncludeManagementEvents') is not True or source in (selector.get('ExcludeManagementEventSources') or []):
        return NOTHING
    return _BASIC.get(selector.get('ReadWriteType'))


def _recorded_by_advanced(selector, source):
    """The same for an advanced selector. None if it has a limit that is not known here."""
    if 'Management' not in selector_values(selector, 'eventCategory', 'Equals'):
        return NOTHING
    kinds = BOTH
    for item in selector.get('FieldSelectors') or []:
        limit = (item.get('Field'), {operator for operator, values in item.items() if operator != 'Field' and values})
        if limit == ('readOnly', {'Equals'}):
            kinds = frozenset(_ADVANCED[value] for value in item['Equals'] if value in _ADVANCED)
        elif limit == ('eventSource', {'NotEquals'}):
            if source in item['NotEquals']:
                return NOTHING
        elif limit != ('eventCategory', {'Equals'}):
            return None
    return kinds


def records_management_events(trail, source, kinds):
    """Whether the trail records the events of a service of these kinds. None if that is unknown, or only for a part.

    source: such as kms.amazonaws.com, or None for all services. A trail can leave out AWS KMS and the RDS Data API because
    of their many events. That is no reason to call the events of all services unknown.
    kinds: CHANGES or BOTH
    """
    if trail.get('ManagementEventsEnabled') is None:
        return None
    recorded = [_recorded_by_basic(selector, source) for selector in trail.get('EventSelectors') or []]
    recorded += [_recorded_by_advanced(selector, source) for selector in trail.get('AdvancedEventSelectors') or []]
    known = NOTHING.union(*(found for found in recorded if found is not None))
    if kinds <= known:
        return True
    return None if known & kinds or None in recorded else False
