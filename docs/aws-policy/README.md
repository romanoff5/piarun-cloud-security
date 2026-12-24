# Least-privilege AWS policy

`scoutsuite-read-only-1.json` and `-2.json` grant exactly the actions the AWS collectors in this checkout call.
There are two files because one customer managed policy is limited to 6,144 characters. Attach both to the scanning role.

- Only `List` and `Read` actions are included. No action returns a secret value, an object body or a decrypted payload.
- `iam:GenerateCredentialReport` refreshes the account credential report. It changes no resource, and the root MFA and
  key-age rules need the report.
- `ec2:DescribeInstanceAttribute` returns instance user data, which can contain secrets that someone placed there. The
  scanner masks detected values, but treat the role and its reports as confidential.
- `Resource` is `*` because most list actions do not support resource-level permissions.
- Not covered: the optional private modules (Cognito, DocumentDB and others) and organization policies that deny access.

The policy was built from source and AWS's published action reference. It has not been tried against a live account, so
a service can still require an additional action. Such a denial appears in the report as an incomplete assessment, not as a pass.

## Changing a collector

`tests/test_aws_minimal_policy.py` fails when a collector gains a call that `tools/aws_policy_actions.json` does not list.
Add the operation with the IAM action and access level from the
[Service Authorization Reference](https://docs.aws.amazon.com/service-authorization/latest/reference/reference_policies_actions-resources-contextkeys.html),
then run `python tools/aws_minimal_policy.py --write`.
