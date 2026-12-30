# Requirements for a rule about the other actions of Amazon S3

X-98 in the [disagreements](../../docs/pci/PCI-02/DISAGREEMENTS.md). The owner chose a rule of its own on 2026-12-30 (E-77). For the writer, with the [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md) and [RULE-FORMAT.md](../../docs/pci/RULE-FORMAT.md). Scout Suite has no such rule.

**Changed since by [ticket 111](several-kinds-requirement.md) (E-79):** a statement with an action of the four kinds is not left out any more.

## `s3-bucket-world-policy-other`

**Write** `description`, `rationale`, `remediation`, `references` and `conditions`. The other fields are given.

| | |
|---|---|
| Item | One statement of a bucket policy, `s3.buckets.id.policy.Statement.id`, as for the two rules beside it |
| Insecure | The statement allows, for everyone and without a condition that limits who that is, at least one action of the list below, **and none of the kinds `Get`, `List`, `Put` and `Delete`** |
| Secure | The statement covers an action of one of the four kinds, or every action: then a rule beside it reports the statement, and this one does not say it twice. Also if it covers no action of the list, is a `Deny`, or is not for everyone |
| Unknown | The statement has neither `Action` nor `NotAction`, or the principal or the condition cannot be read, as for the rules beside it |
| Actions | Case does not matter, `*` and `?` are wildcards, and `NotAction` covers everything that it does not name: a `NotAction` that names the four kinds leaves the list open |
| Level | danger, `D-OPEN` |
| Limit | The list is that of AWS on 2026-12-30 and has to be updated. A `Deny` elsewhere, or S3 Block Public Access, can still stop the request. Some of the actions need more than this statement, such as a replication that is set up in the other account |
| Texts | One text for all these actions, so it has to be true for each. Say what the worst of them allow, and only what the pages support |
| Source | https://docs.aws.amazon.com/service-authorization/latest/reference/list_amazons3.html, https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-with-s3-policy-actions.html, https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html |

## The list

All actions of Amazon S3 that AWS defines for a bucket or an object and that do not begin with one of the four kinds. `s3:CreateBucket` is left out, because a bucket policy belongs to a bucket that is there already. The others that AWS lists are for access points, access grants, batch jobs and Storage Lens, and cannot be opened by a bucket policy.

| For | Actions |
|---|---|
| Objects | `AbortMultipartUpload`, `BypassGovernanceRetention`, `InitiateReplication`, `ObjectOwnerOverrideToBucketOwner`, `ReplicateDelete`, `ReplicateObject`, `ReplicateObjectAnnotation`, `ReplicateTags`, `RestoreObject`, `UpdateObjectEncryption` |
| The bucket | `AllowVendedLogDeliveryForResource`, `CreateBucketMetadataTableConfiguration`, `PauseReplication`, `TagResource`, `UntagResource`, `UpdateBucketMetadataAnnotationTableConfiguration`, `UpdateBucketMetadataInventoryTableConfiguration`, `UpdateBucketMetadataJournalTableConfiguration` |

## Changes after the check (2026-12-30, E-78)

1. **Ask each fact once.** The operator `allowsEveryone` reads the principal too, and says "cannot be decided" if there is none. A bucket without a policy has no statement, so it has no item. The conditions of this rule have to follow from this requirement and the rule format alone, not from the form of the rules beside it.
2. **`dashboard_name`** is written by the writer too: what the checked objects are called, in own words.
3. **The texts say what is not proven.** For 7 of the 18 actions no page shows that a bucket policy can allow them: `AllowVendedLogDeliveryForResource`, `InitiateReplication`, `PauseReplication`, `ReplicateObjectAnnotation`, `TagResource`, `UntagResource` and `UpdateBucketMetadataAnnotationTableConfiguration`. A reader whose statement names only such an action has to learn from the finding that it is not confirmed that others get through, and that the statement should go all the same.
4. `ReplicateTags` is shown in a bucket policy for another account ([page](https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication-change-owner.html)), and `UpdateObjectEncryption` is among the object operations that AWS allows in bucket policies.
