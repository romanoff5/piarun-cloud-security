"""CloudWatch for the rules that ask for one alarm for each event of the CIS AWS Foundations Benchmark 1.2.0."""
from tests.contract.accounts.trails import RECENT
from tests.contract.test_aws_cloudwatch import PATTERNS, alarm, metric_filter


SERVICES = ('cloudwatch',)
GROUPS = {'logs:DescribeLogGroups': {'logGroups': [{'logGroupName': 'trail', 'creationTime': int(RECENT.timestamp() * 1000)}]}}


def _account(filters, alarms=(alarm('about-every-filter'),)):
    return {'cloudwatch:DescribeAlarms': {'MetricAlarms': list(alarms)}, 'logs:DescribeMetricFilters': {'metricFilters': filters}, **GROUPS}


def _filters():
    return [metric_filter('watches-' + category, f'{{ {pattern} }}') for category, pattern in PATTERNS.items()]


def good():
    """Each event has a filter, and an alarm watches the metric of all filters."""
    return _account(_filters())


def silent():
    """Each event is counted, and nobody is told."""
    return _account(_filters(), alarms=())


def bad():
    """The only filter watches something else."""
    return _account([metric_filter('watches-errors', '{ $.errorCode = "Throttling" }')])
