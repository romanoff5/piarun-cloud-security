"""Messaging, ACM, CloudFormation, Config and missing trails. The names are those of tests/contract/accounts/messaging.py."""
from tests.contract.accounts import messaging as account  # noqa: F401  Used by the test.
from tests.contract.aws_account import REGION
from tests.contract.rule_cases import Case


REFUSED = ('sns', 'sqs', 'ses', 'acm', 'cloudformation', 'config', 'cloudtrail')
DOCS = 'https://docs.aws.amazon.com/'
SNS, SES = DOCS + 'sns/latest/dg/sns-security-best-practices.html', DOCS + 'ses/latest/dg/'
SQS = DOCS + 'AWSSimpleQueueService/latest/SQSDeveloperGuide/'
WARNING_ACTIONS = ('GetQueueAttributes', 'GetQueueUrl')


def case(rule, level, insecure, source, **more):
    return Case(rule, rule, level, insecure, source, **more)


CASES = [
    case('acm-certificate-with-close-expiration-date', 'warning', {'soon.example.com', 'expired.example.com'},
         DOCS + 'acm/latest/userguide/managed-renewal.html', excess={'unused.example.com'}, differs='X-14'),
    case('acm-certificate-with-transparency-logging-disabled', 'warning', {'hidden.example.com'},
         DOCS + 'acm/latest/userguide/acm-concepts.html'),
    case('cloudformation-stack-with-role', 'danger', {'stack-role'},
         DOCS + 'AWSCloudFormation/latest/UserGuide/using-iam-servicerole.html'),
    case('cloudtrail-not-configured', 'danger', {REGION},
         DOCS + 'awscloudtrail/latest/userguide/cloudtrail-create-and-update-a-trail.html'),
    case('config-recorder-not-configured', 'warning', {REGION},
         DOCS + 'config/latest/developerguide/stop-start-recorder.html'),
    case('ses-identity-dkim-not-enabled', 'warning', {'nodkim.example.com'}, SES + 'send-email-authentication-dkim.html'),
    case('ses-identity-dkim-not-verified', 'warning', {'pending.example.com'}, SES + 'send-email-authentication-dkim.html'),
    *[Case('ses-identity-world-policy', f'ses-identity-world-{action}-policy', 'danger', {f'{action.lower()}.example.com'},
           SES + 'sending-authorization-policies.html') for action in account.MAIL_ACTIONS],
    *[Case('sns-topic-world-policy', f'sns-topic-world-{action}-policy', 'danger', {'topic-' + action, 'topic-star'}, SNS)
      for action in account.TOPIC_ACTIONS],
    case('sqs-queue-server-side-encryption-disabled', 'warning', {'queue-plain'}, SQS + 'sqs-server-side-encryption.html'),
    *[Case('sqs-queue-world-policy', f'sqs-queue-world-{action}-policy', 'warning' if action in WARNING_ACTIONS else 'danger',
           {'queue-' + action, 'queue-star'}, SQS + 'sqs-security-best-practices.html') for action in account.QUEUE_ACTIONS],
]
