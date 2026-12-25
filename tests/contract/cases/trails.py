"""CloudTrail and CloudWatch. The names are those of tests/contract/accounts/trails.py."""
from tests.contract.accounts import trails as account  # noqa: F401  Used by the test.
from tests.contract.rule_cases import Case


REFUSED = ('cloudtrail', 'cloudwatch', 'logs')
GUIDE = 'https://docs.aws.amazon.com/awscloudtrail/latest/userguide/'
DATA_EVENTS, GLOBAL = GUIDE + 'logging-data-events-with-cloudtrail.html', GUIDE + 'cloudtrail-concepts.html'
RECORDS_NO_GLOBAL_EVENTS = {'trail-noglobal', 'trail-off'}


def case(rule, level, insecure, source, **more):
    return Case(rule, rule, level, insecure, source, **more)


CASES = [
    case('cloudtrail-duplicated-global-services-logging', 'warning',
         ({*account.GOOD_TRAILS, *account.BAD_TRAILS} - RECORDS_NO_GLOBAL_EVENTS), GLOBAL),
    case('cloudtrail-no-cloudwatch-integration', 'warning', {'trail-nologs', 'trail-stopped'},
         GUIDE + 'monitor-cloudtrail-log-files-with-cloudwatch-logs.html'),
    case('cloudtrail-no-data-logging', 'warning', {'trail-nodata'}, DATA_EVENTS),
    case('cloudtrail-no-encryption-with-kms', 'danger', {'trail-nokey'},
         GUIDE + 'encrypting-cloudtrail-log-files-with-aws-kms.html'),
    case('cloudtrail-no-global-services-logging', 'danger', {'trail-noglobal'}, GLOBAL),
    case('cloudtrail-no-log-file-validation', 'danger', {'trail-novalidation'},
         GUIDE + 'cloudtrail-log-file-validation-intro.html'),
    case('cloudtrail-no-logging', 'danger', {'trail-off'}, GUIDE + 'cloudtrail-turning-off-logging.html'),
    case('cloudtrail-partial-data-logging', 'warning', {'trail-nodata', 'trail-somedata', 'trail-off'}, DATA_EVENTS,
         excess={'trail-nologs', 'trail-stopped'}, differs='X-15'),
    case('cloudwatch-alarm-without-actions', 'warning', {'alarm-silent', 'alarm-paused'},
         'https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/alarm-actions.html',
         missed={'alarm-paused'}, differs='X-16'),
]
