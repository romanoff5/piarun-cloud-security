"""Read-only CloudWatch and CloudWatch Logs census with explicit API outcomes.

Do not call the generic get_all_pages helper here: it can swallow AccessDenied
and paginator timeouts and return [], indistinguishable from an empty inventory.
A list that breaks off keeps the pages before the failure, and its status stays unknown.
"""
from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, report_failure
from piarun.providers.aws.facade.listings import add_every_page
from piarun.providers.run_context import get_current_run_context


class CloudWatchFacade(AWSBaseFacade):
    def __init__(self, session):
        super().__init__(session)
        self.metric_filter_collection_status = {}
        self.alarm_collection_status = {}
        self.log_group_collection_status = {}

    @staticmethod
    def _issue(reason):
        context = get_current_run_context()
        if context is not None:
            context.record_collection_issue('partial', 'cloudwatch', reason)

    async def _list_region(self, region, service, operation, field):
        """(entries, whether these are all)"""
        client = AWSFacadeUtils.get_client(service, self.session, region)
        if client is None:
            self._issue(operation + 'ClientUnavailable')
            return [], False
        found = []
        try:
            await add_every_page(found, client, operation, field)
            if not all(isinstance(x, dict) for x in found):
                raise ValueError('MalformedCloudWatchInventory')
            return found, True
        except Exception as error:
            AWSFacadeUtils.record_listing_failure('cloudwatch', error, operation)
            self._issue(operation + 'Incomplete')
            report_failure('Incomplete CloudWatch inventory: ' + operation +
                            ' (' + type(error).__name__ + ')')
            return [x for x in found if isinstance(x, dict)], False

    async def get_alarms(self, region):
        data, complete = await self._list_region(region, 'cloudwatch', 'describe_alarms', 'MetricAlarms')
        self.alarm_collection_status[region] = 'complete' if complete else 'unknown'
        return data

    async def get_metric_filters(self, region):
        data, complete = await self._list_region(region, 'logs', 'describe_metric_filters', 'metricFilters')
        self.metric_filter_collection_status[region] = 'complete' if complete else 'unknown'
        return data

    async def get_log_groups(self, region):
        """Enumerate log groups; denied/partial results never become a clean list."""
        data, complete = await self._list_region(region, 'logs', 'describe_log_groups', 'logGroups')
        self.log_group_collection_status[region] = 'complete' if complete else 'unknown'
        return data
