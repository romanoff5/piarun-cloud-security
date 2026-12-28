"""CloudWatch: alarms, metric filters and log groups of every Region, and which security events they watch."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.cloudwatch.alarms import Alarms
from piarun.providers.aws.resources.cloudwatch.filter_patterns import add_security_categories
from piarun.providers.aws.resources.cloudwatch.log_groups import LogGroups
from piarun.providers.aws.resources.cloudwatch.metric_filters import MetricFilters
from piarun.providers.aws.resources.cloudwatch.security_alerting import add_alerting_status


class CloudWatch(Regions):
    _children = [(Alarms, 'alarms'), (MetricFilters, 'metric_filters'), (LogGroups, 'log_groups')]

    def __init__(self, facade):
        super().__init__(service='cloudwatch', facade=facade)

    async def finalize(self) -> None:
        """Tell for each Region which security events its filters watch, and whether an alarm can follow."""
        statuses = getattr(self.facade.cloudwatch, 'metric_filter_collection_status', {})
        for name, region in self['regions'].items():
            region['metric_filters_pattern_checks'] = add_security_categories(
                region['metric_filters'].values(), complete=statuses.get(name) == 'complete')
            add_alerting_status(self.facade, name, region)  # It reads the categories of the filters.
