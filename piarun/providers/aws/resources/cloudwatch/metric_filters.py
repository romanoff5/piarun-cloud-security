"""The metric filters of CloudWatch Logs in a Region."""
from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInRegion, picked


class MetricFilters(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.cloudwatch.get_metric_filters(self.region), self._parse_metric_filter)

    def _parse_metric_filter(self, raw_filter):
        metric_filter = picked(
            raw_filter, name='filterName', creation_time='creationTime', pattern='filterPattern',
            metric_transformations='metricTransformations', log_group_name='logGroupName')
        name = metric_filter['name']
        # Filters of two log groups can have the same name.
        metric_filter['id'] = get_non_provider_id(f'{name}{metric_filter["creation_time"]}')
        metric_filter['arn'] = self._arn('cloudwatch', '', 'metric-filter', name)
        return metric_filter['id'], metric_filter
