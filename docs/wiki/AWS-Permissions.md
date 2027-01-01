# AWS permissions

[Documentation home](Home.md) | [AWS authentication](AWS-Authentication.md)

## Least-privilege assessment role

Attach both maintained policies to the target scanning role:

- [Policy 1](../aws-policy/scoutsuite-read-only-1.json)
- [Policy 2](../aws-policy/scoutsuite-read-only-2.json)
- [Policy rationale and maintenance](../aws-policy/README.md)

Use files from the same commit as the installed scanner. Both are required for the full documented coverage; they are split to fit AWS customer-managed policy size limits. Replace both together on upgrades. The source-derived policies are not a guarantee of live completeness. Do not grant AdministratorAccess to resolve a missing read.

The policies cover configuration and inventory reads across AWS services including IAM, EC2, VPC, S3, KMS, CloudTrail, Config, CloudWatch, EKS, RDS, GuardDuty and Security Hub. The JSON files are the authoritative action list, rather than a static duplicate in this guide.

## Cross-account access: three separate policies

Example source account 444455556666, target account 111122223333. These identifiers are synthetic. The source role is SecurityAssessmentOperator; the target role is PiarunAuditRole.

### 1. Source identity permission

The source administrator attaches the following permission to the authorised source role (or equivalent permission set):

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": "sts:AssumeRole",
    "Resource": "arn:aws:iam::111122223333:role/PiarunAuditRole"
  }]
}
```

### 2. Target role trust policy

The target administrator creates the assessment role with a trust relationship restricted to the approved source role. Example for third-party access:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {
      "AWS": "arn:aws:iam::444455556666:role/SecurityAssessmentOperator"
    },
    "Action": "sts:AssumeRole",
    "Condition": {
      "StringEquals": {
        "sts:ExternalId": "CUSTOMER_ASSIGNED_EXTERNAL_ID"
      }
    }
  }]
}
```

Replace the principal with the actual authorised IAM role ARN, not a transient assumed-role session ARN. IAM Identity Center roles can have path-qualified ARNs; use the actual role and review lifecycle implications with the administrator. The external ID should be unique to the customer and assigned through the third-party access process. Do not use wildcard trust. For same-organisation access, use the trust conditions required by the organisation instead of blindly copying this example.

### 3. Target role permission policies

Attach both maintained scanner policies linked above. Trust permits assuming the role; it does not grant the role access to cloud resources. Conversely, scanner read permissions do not authorise an external principal to assume the role.

The account administrator can create customer-managed policies from the JSON files in IAM, then attach both to PiarunAuditRole. No scanner-side IAM provisioning is required. Set session duration, access review and engagement expiry according to the agreed scope. Use the role profile from [AWS authentication](AWS-Authentication.md).

## Effective permission boundaries

An allowed action may still be denied by an SCP, permission boundary, session policy, explicit deny, resource policy, endpoint policy or service-specific authorisation. Some organisation-level APIs require an appropriate management or delegated administrator account. Do not broaden the assessment role automatically; agree the scope and document unavailable evidence.

Most inventory operations require Resource "*" because AWS does not support resource-level scoping for those actions. The maintained API Gateway GET permission is restricted to configuration paths. Review partition-specific ARNs before use outside the commercial AWS partition.

## Sensitive operations and exclusions

- iam:GenerateCredentialReport refreshes IAM's credential report; it is a documented exception to purely passive reads and supports credential-age/MFA checks.
- ec2:DescribeInstanceAttribute may return user data containing sensitive material. The scanner masks detected values; treat the role and reports as confidential.
- Cognito app-client details are excluded where the API also returns client secrets.
- The policy is not intended to retrieve secret values, object bodies or decrypted payloads. Optional private modules are not covered.

Do not assume the AWS managed ReadOnlyAccess or SecurityAudit policies are identical to the scanner's maintained policies.

## Validate before assessment

```bash
aws sts get-caller-identity --profile client-audit
scout aws --profile client-audit --preflight --regions eu-central-1
scout aws --profile client-audit --preflight --regions eu-central-1 --services iam s3
```

Preflight performs live reads, not a policy simulation. It honours service and regional scope and checks operations that do not require existing resource identifiers. Other operations remain untested.

| Preflight result | Meaning |
|---|---|
| 0 | All attempted checks answered without denial |
| 201 | At least one check denied or inconclusive |
| Other non-zero | Inspect authentication, initialisation or execution error |

A clean preflight does not prove all required permissions are present. After scanning, inspect Execution Details for service/region gaps and use --strict-completeness when incomplete evidence must produce a non-zero exit.

## Engagement lifecycle

Before: record authorisation, account, role, regions, allowed services and session expiry. During: retain confidential reports, investigate denied actions without widening scope. After: deliver evidence securely, remove or disable temporary access through the account administrator and review outstanding sessions. Do not publish raw reports or credentials.

## References

- [AWS IAM cross-account access](https://docs.aws.amazon.com/IAM/latest/UserGuide/tutorial_cross-account-with-roles.html)
- [AWS external ID](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_create_for-user_externalid.html)
- [AWS policy evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [AWS Service Authorization Reference](https://docs.aws.amazon.com/service-authorization/latest/reference/reference_policies_actions-resources-contextkeys.html)
- [AWS service catalogue](../../piarun/providers/aws/catalogue/)
