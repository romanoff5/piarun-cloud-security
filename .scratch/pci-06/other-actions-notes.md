# Notes for the rule about the other S3 actions (X-98)

Written 2026-12-30.

## The list of actions

Compared with the Service Authorization Reference on 2026-12-30: 181 actions in the main table and two more under "Permission-only actions".

- **None is missing.** Of the actions that do not begin with one of the four kinds, 17 in the main table have the bucket or an object as resource. Without `CreateBucket` these are 16. The other two of the list, `InitiateReplication` and `PauseReplication`, stand only in the second table. Whoever updates the list has to read both tables.
- **I found no action that AWS excludes from bucket policies.** `example-bucket-policies` refers to this reference for the actions that a bucket policy can use. AWS shows or describes a bucket policy for `ReplicateObject`, `ReplicateDelete`, `ReplicateTags`, `ObjectOwnerOverrideToBucketOwner` and `AbortMultipartUpload`, and a `Deny` for `BypassGovernanceRetention` and `ReplicateObjectAnnotation`. For `RestoreObject` it says that the bucket owner can grant it to others, and for the bucket operations in `using-with-s3-policy-actions`, such as `CreateBucketMetadataTableConfiguration`, that a bucket policy can name them.
- **For these I found no bucket policy that allows them**, so it is not proven that a caller from outside gets anywhere with them:
  - `ReplicateObjectAnnotation`: only a `Deny`.
  - `UpdateBucketMetadataAnnotationTableConfiguration`: only in a policy of a role or a user.
  - `InitiateReplication`: only in the policy of the role for Batch Replication.
  - `PauseReplication`: only in the reference, and on none of the pages of the S3 user guide.
  - `TagResource`, `UntagResource`: AWS names the bucket as a resource, but the examples are IAM policies.
  - `AllowVendedLogDeliveryForResource`: needed "on the source bucket" by whoever sets up the delivery, together with permissions of CloudWatch Logs.
- `UpdateObjectEncryption` is one of the object operations that `using-with-s3-policy-actions` permits in bucket policies. It needs four permissions of AWS KMS as well, and by default takes only keys of the account that owns the bucket.
- `TagResource` can matter more than its name says: if ABAC is on for the bucket, policies can decide by its tags. The rationale names the action only as unconfirmed and leaves out this effect, because the guide limits the references.

## Open questions of the first version

All three are answered, see "Revision".

1. **Patterns such as `s3:*Replication` or `s3:*MultipartUpload`.** Of the names in the reference, they match only actions of the list. RULE-FORMAT.md does not say whether `containAction` with `s3:Get*` is met for them, since a name such as `GetReplication` would fit both. If it is, the rule beside this one reports them for `Get`, `List`, `Put` and `Delete`, although they open none of these. If it is not, this rule reports them. In both cases exactly one side has the statement. Please look at what the engine says.
2. **Wildcards in `containAtLeastOneAction`.** RULE-FORMAT.md describes them for `containAction` only. I take it that both operators read an expected action in the same way. If not, the second question needs four `containAction` in an `or`.
3. **`s3:Create*` is reported**, because it covers `CreateBucketMetadataTableConfiguration`. That follows the requirement.

## Conditions of the first version

- The parts for `policy`, `Effect`, the shared file and `allowsEveryone` are equal to the two rules beside it, compared by script.
- There is no question about `s3:*`: a statement that covers every action also covers the four kinds, so the `not` excludes it.

## Pages

- Read for the texts: the three sources of the requirement; `replication-walkthrough-2` (replication from another account, role as principal); `object-lock-managing` (what the bypass permits, and that a request for it is needed). The last two were the added references of the first version.
- Read for the list and the notes: `example-bucket-policies`, `access-points-policies`, `mpuoverview`, `setting-repl-config-perm-overview`, `replication-change-owner`, `s3-batch-replication-policies`, `update-sse-encryption`, `sal-cw-enabling`, `buckets-tagging`, `buckets-tagging-enable-abac`, `metadata-tables-permissions`, and `TagResource`, `UntagResource` and `RestoreObject` of the API reference.
- All pages of the S3 user guide were searched by script for the names of the actions, but not read.

## Checks of the first version

- Own evaluator, not the engine of the product: 241 forms of `Action` and `NotAction`, each with eight principals, six conditions and three values of `Effect`, so 34,704 statements, in two readings of wildcards (question 1). With an absent and a `null` policy, 69,410 outcomes.
- In the first reading, where two patterns meet if one name fits both, every outcome is as expected. In the second, only four patterns differ: `s3:*Object`, `s3:*ToBucketOwner`, `s3:*Replication` and `s3:*MultipartUpload`.
- No statement is reported by this rule and by one beside it, in either reading.
- Open statements that no rule reports cover no action of a bucket or object that is there: `s3:CreateBucket`, `s3:CreateJob`, other services, or a `NotAction` that names all of them.
- Six words in a row: no match with 890 AWS pages, the requirements, the given fields or my earlier texts.

## Revision (2026-12-30, after E-78)

**Changed**

- `conditions`: four questions in place of six, written from the requirement and RULE-FORMAT.md. `allowsEveryone` reads the principal, so the shared file is no longer used, and a bucket without a policy has no item. The paths start at the item: `this` and `Effect`.
- `dashboard_name` is new: "Statements in S3 Bucket Policies".
- `rationale`: says that for some actions it is not confirmed that outsiders get through, with `TagResource` and `PauseReplication` as examples, and that the statement should be removed or limited whichever action it names. The example for a further permission is now `UpdateObjectEncryption`, which one of the required sources covers. So the reference `object-lock-managing` is out.
- `description` and `remediation` stayed in this step.
- **After the independent review** (conditions, title and `dashboard_name` unchanged):
  - `rationale`: `ReplicateObject` now with the versioning that both buckets need (`replication-requirements`), `AbortMultipartUpload` with the key and the upload ID that the caller has to know (`API_AbortMultipartUpload`). The rule excludes the `List` action that shows the IDs.
  - `remediation`, three places: a replication "depends on" the permission in the policy, in place of "fails": another statement or, within one account, the role itself can still allow it. The principal of a replication can be the account of the source bucket or its role, not only a role. `RestrictPublicBuckets` shuts out other accounts as long as AWS counts the policy as public, which can differ from what this rule calls open.
  - `references`: the two pages above are the two additions that the guide permits. `replication-walkthrough-2` is out.

**Corrected in the list above**

- `ReplicateTags`: my entry was wrong. `replication-change-owner` allows it to another account in the policy of the destination bucket. I had looked only at the text around another action on that page.
- `ReplicateObjectAnnotation`: AWS shows only a `Deny` in a bucket policy. I had counted it as shown.
- `UpdateObjectEncryption` is no longer among the unconfirmed actions. The seven that remain are those of the requirement.

**Answers to the questions**

The engine reads wildcards on both sides, so the rule beside this one reports `s3:*Replication`. `containAtLeastOneAction` accepts wildcards. `s3:Create*` is wanted.

**Checks**

- Old and new conditions compared in my evaluator, not in the product's engine: 241 forms of actions, 13 principals, seven conditions and three values of `Effect`, 65,793 statements. No statement is reported by two rules.
- My evaluator showed one difference, for a principal with the key `aws` in lower case, and `{"Service": ...}` was a question to the engine. **Answers of the engine**, as the specifier reports them: both are secure, as before, so my assumption about the lower case was wrong. A principal that is no text, such as `{"AWS": 5}`, is now unknown and was secure.
- Six words in a row: no match with 895 AWS pages, the requirements, the given fields or my earlier texts.

## Separation

Read: this folder and `docs.aws.amazon.com`. Nothing on `nist.gov` was needed. My scripts are deleted. No text of Scout Suite used or remembered for this rule.
