# AWS authentication

[Documentation home](Home.md) | [AWS permissions](AWS-Permissions.md)

Use temporary credentials and an assessment-specific role. Piarun uses boto3/botocore to resolve credentials and calls STS GetCallerIdentity during authentication. The installed command is `scout`.

## Choose a method

| Environment | Recommended route |
|---|---|
| Human assessor | IAM Identity Center profile |
| External consultant | Source identity plus cross-account AssumeRole |
| Corporate credential broker | SDK-compatible credential_process |
| EC2 / ECS / EKS workload | Instance role, task role or configured web identity |
| Temporary credentials from an approved broker | Process-scoped environment variables |
| Legacy IAM user | Named profile with access keys; migrate to temporary credentials |

The scanner selects a named profile first, explicit key parameters second, and the SDK default chain otherwise. Incomplete explicit keys fail rather than falling back to another identity. Avoid mixing credential sources. SDK-backed routes are source-supported, not all independently live-verified.

## IAM Identity Center

Install AWS CLI v2. Select the authorised account and permission set during configuration.

```bash
aws configure sso --profile audit
aws sso login --profile audit
aws sts get-caller-identity --profile audit
scout aws --profile audit --preflight --regions eu-central-1
scout aws --profile audit --regions eu-central-1 --report-dir reports --report-name audit
```

Check Account and Arn against the approved scope. If login expires, repeat aws sso login. Do not copy cached SSO tokens or publish the AWS configuration.

## Cross-account access for consulting and penetration testing

The source account authenticates the assessor; the target account owns the assessment role. No permanent target-account access key is required.

1. Source administrator authorises the assessor's role to assume the specific target role.
2. Target administrator creates PiarunAuditRole with a narrowly scoped trust policy and attaches both scanner permission policies.
3. Assessor configures a role profile and verifies the resulting identity before scanning.
4. Target administrator removes the trust or role after the engagement and manages any outstanding sessions according to the agreed revocation procedure.

See [AWS permissions](AWS-Permissions.md) for both policy examples. Example shared AWS config:

```ini
[profile client-audit]
role_arn = arn:aws:iam::111122223333:role/PiarunAuditRole
source_profile = audit
external_id = CUSTOMER_ASSIGNED_EXTERNAL_ID
role_session_name = piarun-assessment
region = eu-central-1
```

Replace the illustrative account and role. Use external_id only when required by the trust policy; for third-party access use a unique customer-specific value agreed with the customer. It is not a substitute for authenticating the source principal.

```bash
aws sts get-caller-identity --profile client-audit
scout aws --profile client-audit --preflight --regions eu-central-1
scout aws --profile client-audit --regions eu-central-1 --report-dir reports/client-audit --report-name assessment --strict-completeness
```

The SDK obtains temporary role credentials. Role chaining can limit session duration to one hour. Refresh depends on the source session and SDK provider. Enforce MFA through the source identity provider or applicable IAM trust conditions; do not assume an IAM MFA condition represents federated SSO MFA. A profile using mfa_serial may require interactive input.

## Temporary credentials from an external identity provider

An approved broker may supply AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY and AWS_SESSION_TOKEN. Inject all three into the scanner process environment using the broker or your secret-management tooling; never paste values into a command, transcript or shared configuration. With no explicit profile or key parameters:

```bash
aws sts get-caller-identity
scout aws --regions eu-central-1 --no-browser
```

Ensure the shell contains only the intended credential source. Environment credentials do not automatically refresh simply because the scanner runs longer; renew through the broker and rerun if expired. Remove process-scoped credentials when finished.

## External credential process

A named profile can delegate credential retrieval to an approved local executable:

```ini
[profile broker-audit]
credential_process = /absolute/path/to/approved-credential-broker
region = eu-central-1
```

The executable must implement the AWS SDK credential_process JSON contract (Version, AccessKeyId, SecretAccessKey, optional SessionToken and Expiration). Use a trusted executable and protected configuration; stdout must contain only the credential response and stderr must not expose secrets.

```bash
aws sts get-caller-identity --profile broker-audit
scout aws --profile broker-audit
```

## Workload identity

Use the default SDK chain in a workload configured with an EC2 instance profile, ECS task role or web identity federation (for example an EKS service account configured for IAM roles). For web identity the SDK can use AWS_ROLE_ARN and AWS_WEB_IDENTITY_TOKEN_FILE. The workload platform manages the token file; do not read or print it. Do not configure unrelated static keys that override the intended identity.

```bash
aws sts get-caller-identity
scout aws --regions eu-central-1 --no-browser
```

Do not probe metadata endpoints manually. Workload-specific routes require validation in the intended environment.

## Legacy access keys

A named profile configured using aws configure --profile audit is preferable to literal secrets on the command line. The CLI also accepts --access-keys, --access-key-id, --secret-access-key and --session-token. Direct secret arguments can be exposed through process listings or shell history; use secure injection or a profile instead. Never use root account keys.

## Troubleshooting

| Symptom | Action |
|---|---|
| ExpiredToken / expired SSO session | Renew through the original identity provider |
| AssumeRole denied | Check source permission, target trust, external ID and applicable restrictions |
| Unexpected account or ARN | Stop; select the correct profile and remove conflicting credential sources |
| Authentication succeeds but reads fail | Run preflight and inspect Execution Details; see permissions guide |
| Partial explicit credentials | Supply the complete credential set or select a named profile |

Authentication success does not establish assessment completeness. These examples are based on the current source and SDK configuration contract, not live customer testing.

## References

- [Boto3 credentials](https://boto3.amazonaws.com/v1/documentation/api/latest/guide/credentials.html)
- [AWS CLI SSO configuration](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html)
- [AWS role profiles](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-role.html)
- [STS AssumeRole](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html)
- [Scanner authentication source](../../piarun/providers/aws/sign_in.py)
