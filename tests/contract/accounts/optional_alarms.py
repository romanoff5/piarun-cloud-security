"""CloudWatch for the rules that ask for one alarm for each event of the CIS AWS Foundations Benchmark 1.2.0."""
from tests.contract.accounts.trails import good as one_trail, RECENT
from tests.contract.aws_account import ACCOUNT, REGION
from tests.contract.test_aws_cloudwatch import PATTERNS, alarm, metric_filter


SERVICES = ('cloudtrail', 'cloudwatch')
GROUPS = {'logs:DescribeLogGroups': {'logGroups': [{'logGroupName': 'trail', 'creationTime': int(RECENT.timestamp() * 1000)}]}}


def _trail():
    """The answers about one trail of all Regions, which sends its events to the log group `trail`."""
    answers = {name: answer for name, answer in one_trail().items() if name.startswith('cloudtrail')}
    trails = [{**trail, 'CloudWatchLogsLogGroupArn': f'arn:aws:logs:{REGION}:{ACCOUNT}:log-group:trail:*'}
              for trail in answers['cloudtrail:DescribeTrails']['trailList']]
    return {**answers, 'cloudtrail:DescribeTrails': {'trailList': trails}}


def _account(filters, alarms=(alarm('about-every-filter'),)):
    return {**_trail(), 'cloudwatch:DescribeAlarms': {'MetricAlarms': list(alarms)},
            'logs:DescribeMetricFilters': {'metricFilters': filters}, **GROUPS}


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
