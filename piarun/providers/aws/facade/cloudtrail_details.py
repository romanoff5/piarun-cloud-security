"""Status and event selectors of a trail."""
from piarun.providers.aws import AWSFacadeUtils, report_failure, run_concurrently
from piarun.providers.aws.facade.cloudtrail_history import CloudTrailHistoryFacade


class CloudTrailDetailsFacade(CloudTrailHistoryFacade):
    async def _get_and_set_status(self, trail, region):
        # Both trail status and selectors belong to the trail home region.
        home_region = trail.get('HomeRegion') or region
        client = AWSFacadeUtils.get_client('cloudtrail', self.session, home_region)
        if client is None:
            self._record_collection_failure(RuntimeError('client'), 'TrailStatus')
            return
        try:
            status = await run_concurrently(
                lambda: client.get_trail_status(Name=trail['TrailARN'])
            )
            trail.update(status)
        except Exception as error:
            self._record_collection_failure(error, 'TrailStatus')
            report_failure('Unable to retrieve CloudTrail status')

    async def _get_and_set_selectors(self, trail, region):
        home_region = trail.get('HomeRegion') or region
        client = AWSFacadeUtils.get_client('cloudtrail', self.session, home_region)
        trail.setdefault('EventSelectors', [])
        trail.setdefault('AdvancedEventSelectors', [])
        if client is None:
            trail['selector_collection_status'] = 'failed'
            self._record_collection_failure(RuntimeError('client'), 'EventSelectors')
            return
        try:
            # Full TrailARN also covers organization trails from member accounts.
            response = await run_concurrently(
                lambda: client.get_event_selectors(TrailName=trail['TrailARN'])
            )
            if not isinstance(response, dict):
                raise ValueError('MalformedSelectors')
            basic = response.get('EventSelectors', [])
            advanced = response.get('AdvancedEventSelectors', [])
            if not isinstance(basic, list) or not isinstance(advanced, list):
                raise ValueError('MalformedSelectors')
            trail['EventSelectors'] = basic
            trail['AdvancedEventSelectors'] = advanced
            trail['selector_collection_status'] = 'success'
        except Exception as error:
            trail['selector_collection_status'] = 'failed'
            self._record_collection_failure(error, 'EventSelectors')
            report_failure('Unable to retrieve CloudTrail event selectors')
