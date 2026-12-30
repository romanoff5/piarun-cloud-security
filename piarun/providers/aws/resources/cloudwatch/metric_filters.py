"""The metric filters of CloudWatch Logs in a Region."""
from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInRegion, picked


def _name_and_time(raw_filter):
    return f'{raw_filter.get("filterName")}{raw_filter.get("creationTime")}'


class MetricFilters(ListedInRegion):
    async def fetch_all(self):
        listed = await self.facade.cloudwatch.get_metric_filters(self.region)
        # The log group that has the ID made from name and time: that of the last filter, which earlier reports show.
        self._first_choice = {_name_and_time(raw): raw.get('logGroupName') for raw in listed}
        await self._add_entries(listed, self._parse_metric_filter)

    def _parse_metric_filter(self, raw_filter):
        metric_filter = picked(
            raw_filter, name='filterName', creation_time='creationTime', pattern='filterPattern',
            metric_transformations='metricTransformations', log_group_name='logGroupName')
        text, log_group = _name_and_time(raw_filter), metric_filter['log_group_name']
        # A name is unique within a log group only. Two of the same moment need the group, so that none is lost (X-65).
        metric_filter['id'] = get_non_provider_id(text if self._first_choice[text] == log_group else f'{text}{log_group}')
        metric_filter['arn'] = self._arn('cloudwatch', '', 'metric-filter', metric_filter['name'])
        return metric_filter['id'], metric_filter
