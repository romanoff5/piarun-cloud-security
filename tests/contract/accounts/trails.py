"""CloudTrail and CloudWatch: one careful account, and the same account with one resource for each mistake."""
import datetime

from tests.contract.aws_account import ACCOUNT, NOW, REGION, days_ago


SERVICES = ('cloudtrail', 'cloudwatch')
RECENT = NOW - datetime.timedelta(minutes=20)
CAREFUL = {'IncludeGlobalServiceEvents': True, 'LogFileValidationEnabled': True,
           'KmsKeyId': f'arn:aws:kms:{REGION}:{ACCOUNT}:key/1'}


def _data_events(buckets, functions):
    return [{'ReadWriteType': 'All', 'IncludeManagementEvents': True, 'DataResources': [
        {'Type': 'AWS::S3::Object', 'Values': [buckets]}, {'Type': 'AWS::Lambda::Function', 'Values': [functions]}]}]


ALL_DATA = {'EventSelectors': _data_events('arn:aws:s3', 'arn:aws:lambda')}
SOME_DATA = {'EventSelectors': _data_events('arn:aws:s3:::one/', f'arn:aws:lambda:{REGION}:{ACCOUNT}:function:one')}
NO_DATA = {'EventSelectors': [{'ReadWriteType': 'All', 'IncludeManagementEvents': True, 'DataResources': []}]}
ALL_DATA_ADVANCED = {'AdvancedEventSelectors': [{'Name': kind, 'FieldSelectors': [
    {'Field': 'eventCategory', 'Equals': ['Data']}, {'Field': 'resources.type', 'Equals': [kind]}]}
    for kind in ('AWS::S3::Object', 'AWS::Lambda::Function')]}

# settings: what differs from the careful trail. A setting without a value is absent, as in the answers of AWS.
GOOD_TRAILS = {'trail-good': {}}
BAD_TRAILS = {
    'trail-advanced': {'selectors': ALL_DATA_ADVANCED}, 'trail-off': {'logging': False},
    'trail-nologs': {'delivered': None}, 'trail-stopped': {'delivered': days_ago(2)},
    'trail-nodata': {'selectors': NO_DATA}, 'trail-somedata': {'selectors': SOME_DATA},
    'trail-nokey': {'settings': {'KmsKeyId': None}}, 'trail-noglobal': {'settings': {'IncludeGlobalServiceEvents': False}},
    'trail-novalidation': {'settings': {'LogFileValidationEnabled': False}},
}
GOOD_ALARMS = {'alarm-good': {}}
BAD_ALARMS = {'alarm-silent': {'AlarmActions': []}, 'alarm-paused': {'ActionsEnabled': False}}


def _trail(name, data):
    settings = {**CAREFUL, **data.get('settings', {})}
    return {'Name': name, 'TrailARN': f'arn:aws:cloudtrail:{REGION}:{ACCOUNT}:trail/{name}', 'S3BucketName': 'logs',
            'HomeRegion': REGION, 'IsMultiRegionTrail': True, 'HasCustomEventSelectors': True, 'IsOrganizationTrail': False,
            **{key: value for key, value in settings.items() if value is not None}}


def _alarm(name, change):
    return {'AlarmName': name, 'AlarmArn': f'arn:aws:cloudwatch:{REGION}:{ACCOUNT}:alarm:{name}', 'ActionsEnabled': True,
            'AlarmActions': [f'arn:aws:sns:{REGION}:{ACCOUNT}:alerts'], 'OKActions': [], 'InsufficientDataActions': [],
            'StateValue': 'OK', 'MetricName': 'CPUUtilization', 'Namespace': 'AWS/EC2', 'Dimensions': [], 'Period': 300,
            'EvaluationPeriods': 1, 'Threshold': 90.0, 'ComparisonOperator': 'GreaterThanThreshold', **change}


def _account(trails, alarms):
    def status(request):
        data = trails[request['Name'].split('/')[-1]]
        delivered = data.get('delivered', RECENT)
        logs = {'LatestCloudWatchLogsDeliveryTime': delivered} if delivered else {}
        return {'IsLogging': data.get('logging', True), 'LatestDeliveryTime': RECENT, 'StartLoggingTime': days_ago(90), **logs}

    def selectors(request):
        return {'TrailARN': request['TrailName'], **trails[request['TrailName'].split('/')[-1]].get('selectors', ALL_DATA)}

    return {'cloudtrail:DescribeTrails': {'trailList': [_trail(name, data) for name, data in trails.items()]},
            'cloudtrail:GetTrailStatus': status, 'cloudtrail:GetEventSelectors': selectors,
            'cloudwatch:DescribeAlarms': {'MetricAlarms': [_alarm(name, change) for name, change in alarms.items()]}}


def good():
    return _account(GOOD_TRAILS, GOOD_ALARMS)


def bad():
    return _account({**GOOD_TRAILS, **BAD_TRAILS}, {**GOOD_ALARMS, **BAD_ALARMS})
