# P6-E: Cognito and DocumentDB

The last two AWS services without a public collector. Both are in the default scan. They share the properties listed in
[P6E_MORE_SERVICES.md](P6E_MORE_SERVICES.md): complete lists, failed reads as collection gaps, unknown instead of a pass, and
offline checks against the SDK models only. Before, both existed only as optional private modules. Such a module still replaces
the public collector if it is installed.

## Cognito (`cognito`)

Calls: `ListUserPools`, `DescribeUserPool`, `ListUserPoolClients`, `ListIdentityPools`, `DescribeIdentityPool`, `GetIdentityPoolRoles`.

Stored for a user pool: names, ARN, dates, feature plan, estimated users, domains, multi-factor setting, sign-in factors, password policy and
its differences from the baseline, threat protection, registration, deletion protection, sign-in and verified attributes, recovery,
Lambda triggers, key, email and SMS senders, app client names and IDs, tags. For an identity pool: guest access, basic flow, roles, role
mappings, identity providers, tags.

**Not collected:**

- Settings of app clients. `DescribeUserPoolClient` returns the client secret in the same response and IAM cannot leave it out. The report
  says that these settings (sign-in flows, OAuth grants, callback URLs, token lifetimes) are not assessed.
- The external ID of the SMS role, because it protects that role, and the texts of messages.
- Users, groups, identity provider details, risk configuration and log delivery.

| Rule | Level | Flagged when |
|---|---|---|
| `cognito-user-pool-mfa-off` | warning | Multi-factor authentication is off and a password is the only first factor |
| `cognito-user-pool-weak-password-policy` | warning | Weaker than the defaults of AWS control Cognito.3 |
| `cognito-user-pool-threat-protection-not-enforced` | review | Off, or in audit mode |
| `cognito-user-pool-open-registration` | review | People can create their own account |
| `cognito-user-pool-deletion-protection-off` | review | Deletion protection is off |
| `cognito-identity-pool-guest-access` | warning | Guests get AWS credentials |
| `cognito-identity-pool-classic-flow` | review | The basic (classic) flow is allowed |

The permissions of the guest role are not evaluated by these rules. The identity pool shows the role, and the IAM rules assess it.

## DocumentDB (`docdb`)

Calls: `DescribeDBClusters`, `DescribeDBClusterParameters` once for each parameter group, `ListTagsForResource`, `DescribeDBClusterSnapshots`,
and `DescribeDBClusterSnapshotAttributes` for each manual snapshot. IAM checks them as `rds:` actions. Only
`rds:DescribeDBClusterParameters` is new in the policy.

DocumentDB shares its API with RDS and Neptune, so the collector keeps only rows with the engine `docdb`. The RDS service can still list the
same snapshots, and `rds-snapshot-public` can then report the same snapshot a second time. That rule is unchanged.

| Rule | Level | Flagged when |
|---|---|---|
| `docdb-cluster-not-encrypted` | warning | Storage is not encrypted |
| `docdb-cluster-tls-disabled` | warning | The parameter `tls` is `disabled` |
| `docdb-cluster-without-audit-logs` | warning | The parameter `audit_logs` or the export of the audit log is off |
| `docdb-cluster-deletion-protection-off` | review | Deletion protection is off |
| `docdb-cluster-short-backup-retention` | warning | Automatic backups are kept for fewer than 7 days |
| `docdb-snapshot-public` | danger | Every AWS account can restore the snapshot |

- AWS control DocumentDB.6 also fails for the value `enabled`, which does not set a minimum TLS version. This rule does not; the report shows
  the value.
- Elastic clusters use a separate API and are not collected.

## Rollback

Revert the commit. Older reports have no section for these services and still open.
