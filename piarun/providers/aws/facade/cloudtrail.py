"""CloudTrail: the trails with their status and event selectors, and the history of the root user."""
from piarun.providers.aws import AWSFacadeUtils, get_and_set_concurrently, report_failure, run_concurrently
from piarun.providers.aws.facade.cloudtrail_details import CloudTrailDetailsFacade
from piarun.providers.aws.gaps import error_code

REFUSED = ('AccessDenied', 'AccessDeniedException', 'UnauthorizedOperation')


class CloudTrailFacade(CloudTrailDetailsFacade):
    def __init__(self, session=None):
        super().__init__(session)
        self.trail_inventory_status = {}  # Region: unknown, complete, denied or failed

    async def get_trails(self, region: str) -> list:
        """The trails that AWS lists in a Region. After a failure [], and `trail_inventory_status` says so."""
        self.trail_inventory_status[region] = 'unknown'
        regional_client = AWSFacadeUtils.get_client('cloudtrail', self.session, region=region)
        if regional_client is None:
            self._record_collection_failure(RuntimeError('client'), 'DescribeTrails')
            self.trail_inventory_status[region] = 'failed'
            return []
        try:
            trails = (await run_concurrently(regional_client.describe_trails))['trailList']
        except Exception as error:
            self._record_collection_failure(error, 'DescribeTrails')
            report_failure(f'DescribeTrails failed in {region}: {type(error).__name__}: {error}')
            self.trail_inventory_status[region] = 'denied' if error_code(error) in REFUSED else 'failed'
            return []
        await get_and_set_concurrently([self._get_and_set_status, self._get_and_set_selectors], trails, region=region)
        self.trail_inventory_status[region] = 'complete'
        return trails
