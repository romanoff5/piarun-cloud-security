# 30 — AWS enrichment steps

Status: done (2026-12-29), local `main` only
Phase: PCI-05. Size: L. Blocked by: [25](25-aws-collectors-iam-kms.md), [26](26-aws-collectors-network.md), [27](27-aws-collectors-storage-databases.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-26](../../pci-05/spec.md) (E-47):** 767 of 981 lines of `provider.py` are inherited. Attack paths, relationship graph and coverage matrix are own code: they move. Where this ticket says otherwise, the plan applies, also for the way back.

## Goal

Named steps replace the class that joins services in a fixed order.

## Scope

- `aws/provider.py`, 913 lines, 805 of them inherited. One step for each topic with declared inputs.
- Move attack paths, relationship graph and coverage matrix (C13).

## Tests

- Each step with complete, incomplete and missing inputs.
- The golden data of the attack paths stays equal.

## Acceptance

- A step with a missing input reports a gap and does not stop the scan.

## Rollback

Revert the commits, the last one first. The inherited code is removed, as for the collectors (E-50, decision C). No saved data depends on them.

## Result (2026-12-29)

37 named steps in `piarun/providers/aws/steps` join the services. Each names the services that it needs, and [order.py](../../../piarun/providers/aws/steps/order.py) is the only place with the order. Before, one class and names of callbacks in `metadata.json` had it.
The inherited part was written new from a [requirement](../../pci-05/joining-requirement.md) and its tests by a helper that has not read the inherited file. Attack paths, data paths, exposure and coverage are own code: what was still in `provider.py` was moved.
There are 715 inherited lines less (`PCI-05`: 2,504 to 1,789).

| Commit | What |
|---|---|
| `5c7168686` | Requirement and 137 tests, passed by the inherited code |
| `62b459a56` | The steps replace the class |
| `1a9819030` | A missing input is a gap and does not stop the scan |
| `94ac768e5` | X-07 is repaired (approved with E-50) |
| `b7fcb1480` | The record of evidence follows both |
| `4c2a16350` | X-78 is repaired (E-63) |

### What is different

1. **The replacement alone changes no result of an undamaged inventory**: 562 joins, 44 whole scans with the rule set `detailed` (complete, sparse, throttled, refused, failing, careful and careless accounts) and the 28 records of the collection were equal. The golden data of the attack paths is unchanged. Differences with damaged data are in the text of the commit.
2. **A missing input does not stop the scan.** Before, 630 of 4,985 joins, most of them with damaged data, ended with an exception, which is exit code 105 and no report. Now none does. Each leaves the gap `StepIncomplete.NAME` for the whole account, and the other steps run.
3. **The report says which step is incomplete.** Before, a failure of a step made every finding incomplete, but if there was another gap, the report did not name this one, and the coverage matrix called other services complete. Now it names the step, and **all rows of the matrix are incomplete, as the findings already were**. The findings of the 44 scans are the same.
   The gap has the name of the step in place of `UnclassifiedError`.
4. **X-07: a network ACL that denies a part and then opens everything is reported.** `vpc-custom-network-acls-allow-all-ingress` and `-egress`, and `vpc-subnet-with-allow-all-ingress-acls` and `-egress-acls` can find more. The filter for instances with open network ACLs can show more.
5. **X-78: what was deleted does not make the scan incomplete.** A flow log of a deleted subnet, the deleted security group of a terminated EMR cluster, and an EMR cluster that names several subnets were failures. Every finding was incomplete then, and now none is for this reason. Clusters after one with several subnets are no longer shown twice.
   An unknown group of a cluster that is not terminated stays a gap, and so do subnets and groups that AWS refuses.

No new permission, no other request, the same exit codes, resource IDs, exception IDs and report keys. Reports of earlier versions can be read as before.

### What stays in `provider.py`

| What | Why | Until |
|---|---|---|
| Constructor, name of the report, head of the class; 35 inherited lines | It is the shell that the service list and the report use | [31](31-aws-catalogue-switch.md) |
| Names of callbacks in `metadata.json` | AWS does not read them any more; the file is not in the scope of this ticket | [31](31-aws-catalogue-switch.md) |
| Callbacks in `ScoutSuite/providers/base/provider.py` | Other providers use them | PCI-11 |

### Checks

On Windows, before each commit: `flake8`, the ratchet, the import boundaries, the ledger, the inherited lines and the AWS policy without problems, and the tests of the changed area. The comparisons above ran on Windows too.

The whole suite ran on GitHub (owner, 2026-12-29), on the branch `ticket-30`: [every gate passed](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52422893892) at `b7fcb1480` on Linux and Windows, with 6,896 tests each. The [run before](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52421421053) failed in two tests of the recorded evidence, which still had the results from before the gaps of the steps and X-07.

The speed test of the suite passed there. The speed scan was not compared with the numbers before this ticket.

Not checked: a real AWS account. The comparison knows only synthetic inventories.

### Open, for the owner

All are as before this ticket, and none of these is repaired. Details: [DISAGREEMENTS](../../../docs/pci/PCI-02/DISAGREEMENTS.md).

| Fault | Recommendation |
|---|---|
| X-68: a group is reported as unused although a service that can use it was refused | Repair: the finding is unknown then |
| X-59: an EMR cluster is shown in the VPC of another one | Repair: use only the group and subnets of the cluster itself; otherwise its VPC is unknown |
| X-79: a network ACL that is open for IPv6 only looks closed | Repair together with X-06. Can bring new findings |
| X-71, X-72, X-74: the attack surface misses rules for one port and shows internal load balancers | Repair together: the page can make a public database look closed. No finding changes |
| X-73: the page of a bucket misses identities whose policy names the bucket | Repair, or say on the page what is missing |
| X-80: a peering connection of a deleted VPC makes the scan incomplete | Low priority: only for a while after the VPC was deleted |
| X-75, X-76, X-77: relations without data, functions with the same name, double entries with `--local` | Low priority; X-75 with ticket 31 |
