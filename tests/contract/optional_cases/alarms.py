"""One rule for each event that the CIS AWS Foundations Benchmark 1.2.0 asks to watch, recommendations 3.1 to 3.14."""
from tests.contract.accounts import optional_alarms as account  # noqa: F401  Used by the test.
from tests.contract.rule_cases import Case


REFUSED = ('cloudtrail', 'cloudwatch', 'logs')
SOURCE = 'https://docs.aws.amazon.com/securityhub/latest/userguide/cloudwatch-controls.html'
EVENTS = ('aws-configuration-changes', 'cloudtrail-configuration-changes', 'cmk-deletion', 'console-authentication-failures',
          'iam-policy-changes', 'nacl-changes', 'network-gateways-changes', 'root-usage', 'route-table-changes',
          's3-policy-changes', 'security-group-changes', 'signin-without-mfa', 'unauthorized-api-calls', 'vpc-changes')

OTHER_NAMES = {'signin-without-mfa': 'console_login_mfa'}

CASES = [Case(f'logs-no-alarm-{event}', f'logs-no-alarm-{event}', 'warning',
              {OTHER_NAMES.get(event, event.replace('-', '_'))}, SOURCE) for event in EVENTS]
