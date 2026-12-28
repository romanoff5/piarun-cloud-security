"""CloudTrail: the trails and the writes of the root user in every Region."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.cloudtrail.collection_status import add_collection_status
from piarun.providers.aws.resources.cloudtrail.root_write_events import RootWriteEvents
from piarun.providers.aws.resources.cloudtrail.trails import Trails


def _records_global_services(trail, region):
    """Whether the trail belongs to this Region and records global services now. None if that is unknown."""
    home = trail.get('HomeRegion')
    if home not in (None, region):
        return False  # Its home Region counts it.
    settings = (trail.get('IncludeGlobalServiceEvents'), trail.get('IsLogging'))
    if False in settings:
        return False
    # Every Region lists a trail of all Regions. Without its home it could be counted more than once.
    listed_everywhere = home is None and trail.get('IsMultiRegionTrail')
    return None if None in settings or listed_everywhere else True


def _at_least(number, answers, complete):
    """Whether so many of the answers are true. None if that depends on the unknown ones.

    complete: whether these are all answers. If not, any number of them can be missing, so too few are never false.
    """
    sure = answers.count(True)
    if sure >= number:
        return True
    return False if complete and sure + answers.count(None) < number else None


class CloudTrail(Regions):
    _children = [(Trails, 'trails'), (RootWriteEvents, 'root_write_events')]

    def __init__(self, facade):
        super().__init__(service='cloudtrail', facade=facade)

    async def finalize(self) -> None:
        """Tell which lists are complete, and how often the events of global services are recorded."""
        add_collection_status(self.facade, self['regions'])
        recording = [_records_global_services(trail, name)
                     for name, region in self['regions'].items() for trail in region['trails'].values()]
        complete = all(region['trails_inventory_status'] == 'complete' for region in self['regions'].values())
        self['IncludeGlobalServiceEvents'] = _at_least(1, recording, complete)
        self['DuplicatedGlobalServiceEvents'] = _at_least(2, recording, complete)
