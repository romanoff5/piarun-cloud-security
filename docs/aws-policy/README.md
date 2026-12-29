# Least-privilege AWS policy

`scoutsuite-read-only-1.json` and `-2.json` grant exactly the actions the AWS collectors in this checkout call.
There are two files because one customer managed policy is limited to 6,144 characters. Attach both to the scanning role.
After an update, replace both files: an action can move from one to the other.

- Only `List` and `Read` actions are included. No action returns a secret value, an object body or a decrypted payload.
- `iam:GenerateCredentialReport` refreshes the account credential report. It changes no resource, and the root MFA and
  key-age rules need the report.
- `ec2:DescribeInstanceAttribute` returns instance user data, which can contain secrets that someone placed there. The
  scanner masks detected values, but treat the role and its reports as confidential.
- `Resource` is `*` because most list actions do not support resource-level permissions. The exception is API Gateway, which
  has one read action, `apigateway:GET`, for everything. It is limited to APIs, stages, routes and domain names, so the role
  cannot read API key values. The ARNs name the `aws` partition; change it for GovCloud or China.
- Settings of Cognito app clients are left out, because `cognito-idp:DescribeUserPoolClient` also returns the client secret.
- Not covered: optional private modules and organization policies that deny access.

The policy was built from source and AWS's published action reference. It has not been tried against a live account, so
a service can still require an additional action. Such a denial appears in the report as an incomplete assessment, not as a pass.

## Checking a role before a scan

```
python scout.py aws --preflight --regions eu-central-1
```

It sends one small read for each operation in the policy that needs no existing resource, prints the denied IAM actions
and exits without scanning. Without `--regions` it checks the session's default Region.

- Exit code 0: every check was answered and none was denied. 201: something was denied or got no clear answer.
- About half of the operations need an existing resource, such as a bucket name. They are counted as not checked, so a
  clean preflight does not prove that a scan will be complete.
- After a scan, **Execution Details** lists the denied actions per service and Region.

## Changing a collector

`tests/test_aws_minimal_policy.py` fails when a collector gains a call that the
[catalogue of services](../../piarun/providers/aws/catalogue/) does not list. Add the operation to the file of the service, with the IAM action and access level from the
[Service Authorization Reference](https://docs.aws.amazon.com/service-authorization/latest/reference/reference_policies_actions-resources-contextkeys.html),
then run `python tools/aws_minimal_policy.py --write`.
