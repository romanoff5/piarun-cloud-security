# The other actions of Amazon S3: `s3-bucket-world-policy-other`

Read in the documentation of AWS on 2026-12-30, for X-98 (E-77, E-78). How the rule treats statements with actions of several kinds is that of [ticket 111](../../../.scratch/pci-01r/issues/111-s3-statements-of-several-kinds.md) (E-79). `tests/test_s3_open_actions.py` compares the table with the [actions that AWS has](ACTION-TABLE.md).

**The rule has no list since ticket 109 (E-84):** it reports every action of Amazon S3 that is none of the kinds `Get`, `List`, `Put` and `Delete`. The 18 below are those that AWS names for a bucket or an object, so the ones that can open something. `CreateBucket` is not among them, because the bucket is there already.

**What the rule proves:** a statement of a bucket policy names such an action for everyone, without a condition that limits who that is. **It does not prove** that a caller from outside gets through. Nothing here was tried with a real account.

**Limits of the rule**

- **A finding can be about an action that opens nothing today:** one that AWS names for something else, such as `s3:CreateJob`, or one that AWS does not have, such as `s3:RestoreNothing`. The statement is open all the same, and AWS advises to remove it (BPA). The text of the finding says so.
- The table below is that of 2026-12-30, and is looked at again with the [table of actions](ACTION-TABLE.md).
- `Allow` with `NotPrincipal` cannot be decided today. [Ticket 112](../../../.scratch/pci-01r/issues/112-allow-with-notprincipal.md)

| Status | Meaning |
|---|---|
| Example | AWS shows a bucket policy that allows the action to another account |
| Statement | AWS says that this class of operations is allowed in bucket policies, and lists the action in the class. No example with another account was found |
| Not confirmed | No page that was read says or shows that a bucket policy can allow it, and none says clearly that it cannot. [Ticket 110](../../../.scratch/pci-01r/issues/110-s3-actions-not-confirmed.md) |

The column "Resource" names buckets and objects only. `TagResource` and `UntagResource` also exist for access points, S3 Access Grants and Storage Lens groups, and some object actions for objects behind an access point.

| Action | What it is for | Resource | Status | Limits and prerequisites | Pages |
|---|---|---|---|---|---|
| `AbortMultipartUpload` | Stop an upload in parts that is not finished | object | Statement | The caller has to know the key and the ID of the upload | P, MP |
| `BypassGovernanceRetention` | Pass the governance mode of Object Lock | object | Statement | Has an effect only together with the permission to delete the version or to change its retention, and only with Object Lock | P |
| `ObjectOwnerOverrideToBucketOwner` | Give replicas to the owner of the destination | object | Example | Only for a replication from another account with this option | RCO |
| `ReplicateDelete` | Replicate delete markers | object | Example | Not for the deletion of a version | RO, RW |
| `ReplicateObject` | Replicate objects into the bucket | object | Example | The source has to be set up, and versioning has to be on in both buckets; KMS and Object Lock need more | RO, RW, RR |
| `ReplicateTags` | Replicate the tags of objects | object | Example | As above | RCO |
| `RestoreObject` | Restore an archived object for a time | object | Statement | Only for archived objects | P, RST |
| `UpdateObjectEncryption` | Change the encryption of an object | object | Statement | Needs four permissions of AWS KMS that a bucket policy cannot give; by default only with keys of the account of the bucket | P, UE |
| `CreateBucketMetadataTableConfiguration` | Set up the metadata tables of a bucket | bucket | Statement | Needs permissions of S3 Tables as well | P, MT |
| `UpdateBucketMetadataInventoryTableConfiguration` | Switch the inventory table on or off | bucket | Statement | Needs permissions of S3 Tables as well | P, MT |
| `UpdateBucketMetadataJournalTableConfiguration` | Change how long the journal table keeps records | bucket | Statement | | P, MT |
| `AllowVendedLogDeliveryForResource` | Set up the delivery of access logs through CloudWatch Logs | bucket | Not confirmed | AWS names it as a permission of the caller, with others of CloudWatch Logs | SAL |
| `InitiateReplication` | Start the replication of objects that are there already | object | Not confirmed | Shown only for the role of Batch Operations. See the note on permission-only actions | BR, SL |
| `PauseReplication` | Pause the replication of a bucket | bucket | Not confirmed | Used by AWS FIS together with the permissions to read and write the replication, and shown there in an identity policy only. See the note on permission-only actions | SL, FIS |
| `ReplicateObjectAnnotation` | Replicate the annotations of objects | object | Not confirmed | A bucket policy is shown with `Deny` only | RO |
| `TagResource` | Add tags to a bucket | bucket | Not confirmed | AWS names the bucket as a resource, and shows policies of IAM only | TR, SL |
| `UntagResource` | Remove tags from a bucket | bucket | Not confirmed | As above | UR, SL |
| `UpdateBucketMetadataAnnotationTableConfiguration` | Change the annotation table of a bucket | bucket | Not confirmed | Not in the table of bucket operations; shown in an identity policy only. Needs permissions of S3 Tables, and `iam:PassRole` if the role is set or changed | MT, UA |

**Permission-only actions:** the reference has a table of its own for `InitiateReplication` and `PauseReplication`, and says that they can only be used in statements of IAM policies. A bucket policy is written in the same language, so this is no clear no. It is the closest that AWS comes to one.

## Statements with actions of several kinds

Since 2026-12-30 (E-79). Each finding is about something of its own:

| Finding | The statement lets everyone do |
|---|---|
| `s3-bucket-world-policy-star` | every action of Amazon S3: `*`, `s3:*`, or a `NotAction` that names none of S3. One pattern has to do it alone: `s3:A*` to `s3:Z*` together have the findings below instead |
| `s3-bucket-world-Get-policy`, `-List-`, `-Put-`, `-Delete-` | an action of this kind, and not every action |
| `s3-bucket-world-policy-other` | any other action of Amazon S3, and not every action |

- **Apart from a statement for every action, no finding depends on another one**, so a statement can have up to five. Before, `s3-bucket-world-policy-other` was silent beside the four kinds.
- **Every action is one finding and not six**, because it is one mistake with one remedy (E-75). It belongs to `s3-bucket-world-policy-star` also in a ruleset that switches this rule off: then nobody reports such a statement. The rulesets `default` and `detailed` have all six entries on. `cis-1.2.0` has `star` only.
- **In a ruleset of a user, a statement can lose its last finding.** Without `s3-bucket-world-policy-other`, an open `s3:*MultipartUpload` has none; before, the four kinds reported it under a wrong name. Without `s3-bucket-world-policy-star`, `s3:?*` has none, like `s3:*`. So switch these two off only if that is wanted.
- **Actions are read by the same operators in all three rule files.** No rule has a list of patterns of its own to leave something to another rule.

| Exceptions | |
|---|---|
| For one finding of a statement | It hides this finding only |
| Saved before this change, with a key | It still holds for the same statement. It does not cover the new finding |
| The statement changes, also by one more action | It ends, because the [key](../../../GLOSSARY.md) is made from the whole statement. Every finding of the statement comes back |
| An old entry without a key | It names a position and hides the finding of its own rule there, whatever the statement says now. For `s3-bucket-world-policy-other`, this can be a finding that is new since this change. The report calls it uncertain |

**More findings are expected.** A statement with `s3:GetObject` and `s3:RestoreObject` had one and has two; `NotAction` with `s3:DeleteBucket` had four and has five. This corrects the coverage and is no regression: the statement was open before. If the principal or the condition of such a statement cannot be read, this rule now says "unknown" and the check is incomplete; before, it called the statement secure without looking.

## Pages

| | |
|---|---|
| P | https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-with-s3-policy-actions.html |
| SL | https://docs.aws.amazon.com/service-authorization/latest/reference/list_amazons3.html, with the table of permission-only actions |
| RO | https://docs.aws.amazon.com/AmazonS3/latest/userguide/setting-repl-config-perm-overview.html |
| RCO | https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication-change-owner.html |
| RW | https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication-walkthrough-2.html |
| RR | https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication-requirements.html |
| MP | https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html |
| FIS | https://docs.aws.amazon.com/fis/latest/userguide/fis-actions-reference.html, and its [example policy](https://docs.aws.amazon.com/fis/latest/userguide/security_iam_id-based-policy-examples.html), both read by the reviewer |
| BPA | https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html |
| BR | https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-batch-replication-policies.html |
| RST | https://docs.aws.amazon.com/AmazonS3/latest/API/API_RestoreObject.html |
| UE | https://docs.aws.amazon.com/AmazonS3/latest/userguide/update-sse-encryption.html |
| MT | https://docs.aws.amazon.com/AmazonS3/latest/userguide/metadata-tables-permissions.html |
| UA | https://docs.aws.amazon.com/AmazonS3/latest/API/API_UpdateBucketMetadataAnnotationTableConfiguration.html |
| SAL | https://docs.aws.amazon.com/AmazonS3/latest/userguide/sal-cw-enabling.html |
| TR, UR | https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_TagResource.html, https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_UntagResource.html |

## How names of actions are compared

[IAM](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_action.html) reads `*` and `?` as wildcards and no difference between capitals and small letters.

| A pattern | This rule |
|---|---|
| fits an action of none of the four kinds | It counts, for example `s3:Re*` |
| fits only an action that a bucket policy cannot allow, such as `s3:CreateJob` | It counts (E-84). Before, it had no finding |
| fits no action that AWS has, such as `s3:RestoreNothing` or `s3:*Nothing` | It counts (E-84), because AWS may add the action later. `s3:GetNothing` is a finding of `Get` |
| fits an action whose resource is not in the statement, for example `s3:RestoreObject` with the ARN of the bucket only | It counts, although it opens nothing. The rules beside it do the same |
| has a wildcard before the part that tells the kind, such as `s3:*Restore*` | The [table of actions](ACTION-TABLE.md) says which actions it means. Each rule reports its own (X-99) |
