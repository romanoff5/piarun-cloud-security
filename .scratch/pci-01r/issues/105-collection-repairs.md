# 105 — X-40 to X-43: pages that nobody read, and scans without a report

Status: done
Phase: PCI-05. Size: M. Blocked by: none.
Approval: owner, 2026-12-26 (E-51).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The four faults that the [record of collection](104-collection-reference.md) showed are repaired before the base is replaced.

## Result (2026-12-26)

| Fault | Before | After |
|---|---|---|
| X-40 | Eleven listings read the first page only, without a gap: users of an IAM group, access keys, MFA devices, tags of users and roles, aliases of a KMS key, tags and backups of a DynamoDB table, policies of the role of a function, VPCs, subnets, images | Every page is read. An error on any page is a gap, as before |
| X-41 | The policy of an S3 Multi-Region Access Point was never read, and each one was a gap | The policy in force is read. A different one that is on its way is kept as `proposed_policy_document` |
| X-42 | If AWS refused `DescribeSecurityGroups` and there was a load balancer, the scan ended with exit code 105 and without a report | The report is written, with the gap. The groups of the load balancer have their ID and no rules |
| X-43 | A resource without an ID ended the scan in the same way | It is a gap with the code `M10Q-...` |

- **Changed reports:** accounts with more than one page show more resources and can have **more findings**. `tags` of IAM users and roles no longer has `Marker` and `ResponseMetadata`, which describe the transport and not the account.
- **Threat:** a user or VPC on the second page was never assessed, and nothing said so. A missing permission could cost the whole report.
- **Checks:** 19 tests of `tests/test_collection_repairs.py` failed before the repair. Each of the 160 operations of the joint scan was refused once: `DescribeSecurityGroups` was the only one that lost the report.
  The records of eleven services were written again; the comparison showed additions only, apart from the two transport fields. Mock clients of two test files learned to answer in pages; no expectation changed.
- `tests/data/default-output.json`: the digest of IAM is new. Compared field by field with the commit before: only `ResponseMetadata` of the tags of users is gone.
- **Structure:** reading pages is `facade/listings.py`, the policies of S3 Control are `facade/s3_policies.py`. Every changed file is shorter than before, and the recorded limits went down.
- **Requests:** one more for each further page. In the generated account, where every list has two pages, that is 810 and not 703.
- **Permissions:** the same operations. **Rollback:** revert.

`DescribeStacks` is still asked once: the request names one stack, so there is no second page.
