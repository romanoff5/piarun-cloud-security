# P6-D: attack paths that end at data

P5-D reports paths to admin-looking roles only. The CloudGoat `ecs_privesc_evade_protection` target has
`AmazonS3FullAccess` and is not an admin, so that path was a known false negative. P6-D reports it.

## Specification

**Data role.** A role in the scanned account whose identity policies allow access to *every* resource of a kind. The check
uses a resource name that no real policy would contain, so access to named resources never counts.

| Class | Any one of these actions |
|---|---|
| `s3_objects` | `s3:GetObject` |
| `secrets` | `secretsmanager:GetSecretValue` |
| `ssm_parameters` | `ssm:GetParameter`, `ssm:GetParameters`, `ssm:GetParametersByPath` |
| `rds_snapshot_sharing` | `rds:ModifyDBSnapshotAttribute`, `rds:ModifyDBClusterSnapshotAttribute` |
| `kms_decrypt` | `kms:Decrypt`; shown next to another class, never a target alone |

Broad access inside one Region counts. Admin-looking roles are left to P5-D.

**Path.** An IAM role or user can reach the data role through a P5-D workload route (Lambda, EC2 or ECS with
`iam:PassRole`) or through `sts:AssumeRole` with an unconditional trust. A path is reported only for classes that the
source does not already have.

**Output.** `iam.data_paths_p6d` (graph), `p6d_*` fields on roles and users, and two `review` rules:
`iam-p6d-role-data-path` and `iam-p6d-user-data-path`. Each finding card cites its graph edge.

**Evidence.** Every path is `POTENTIAL` with `MEDIUM` confidence. An identity stays `unknown` when its policy inventory is
incomplete, it has a permissions boundary, or a relevant condition cannot be evaluated. The *name* of an AWS managed policy
is not evidence: its document must have been collected. A missing path is `unknown`, never a pass.

## Limits

- SCPs, RCPs, resource policies, session policies and permissions boundaries are not evaluated.
- Whether the data is sensitive is not known. Roles limited to one important bucket or secret are not targets.
- `AmazonSSMManagedInstanceCore` allows `ssm:GetParameter` on every parameter, so instance roles that use it count as
  `ssm_parameters` roles. The access is real; expect such paths from anyone who can launch instances with that role.
- EKS workload identity and cross-account principals are covered by P5-D for admin roles only.
- No AWS call or permission is added.

Rollback: revert the commit. The new fields and rules are additive.
