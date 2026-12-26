# 24 — Move local AWS modules to the new runtime

Status: done
Phase: PCI-05. Size: L. Blocked by: [22](22-provider-runtime.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-26](../../pci-05/spec.md) (E-47):** 156 own files with 16,652 lines; 93 import inherited modules. **They are moved, not rewritten:** imports and path change, nothing else. This replaces the numbers 89, 50 and 251 below. Where this ticket says otherwise, the plan applies, also for the way back.

## Goal

The 89 local modules with inherited imports lose them; the 50 others move as they are.

## Scope

- Batches of at most ten modules, each with its own commit and ledger entries.
- Check of the 251 upstream lines that these modules still contain.

Not in scope: new features in these modules.

## Tests

- The present tests of each module pass before and after.

## Acceptance

- No local module imports inherited code.
- Inventory and gaps are the same.

## Rollback

Revert the commit of a batch, the last one first.

## Result (2026-12-26)

131 own files are in `piarun`, in 15 batches with one commit each: `providers/aws/facade`, `providers/aws/resources`, the preflight, the policy actions and the coverage matrix. Folders and names are the same as before.
`address_ranges.py` went to `piarun/model`, because the evidence of saved reports uses it and must not load the AWS SDK.

- **Moved, not rewritten.** A script compared the syntax tree and the comments of every file with the version before. What differs besides imports:
  - 23 classes have no constructor of their own any more. It was the same three lines each time and is now in `RegionResources`. These lines were nearly all of the inherited lines in own modules.
  - `facade/listing.py` reports a failure with `report_failure` of the base, and `cdn_ranges.py` writes to the log `scout` itself. Both used the console of the inherited program. The error list of the report is the same;
    the line in the console no longer begins with the file name and line number.
- The inherited program reaches the moved modules through `ScoutSuite/bridge/aws_collectors.py`. The table of services in `facade/base.py` looks there first.
- Two data files moved too: `policy_actions.json` and the catalogue of address ranges of CDNs.

**20 own files stay in `ScoutSuite/providers/aws` for now:**

| Files | Reason | Until |
|---|---|---|
| EventBridge, Kinesis, MSK (3 each) | They use `analyze_policy` of `secretsmanager/secrets.py`, a mixed file | [27](27-aws-collectors-storage-databases.md) or [29](29-aws-collectors-messaging-compute.md) |
| `secret_detection.py`, ECS (4), SageMaker (6) | They use the list of 87 secret patterns in `providers/utils.py`, which is from Scout Suite | A list of our own |

**Checks on Windows:** 6,188 tests, the browser checks of the report, the report budgets, a wheel with both data files, and a scan of all services in which every second page is refused: findings, inventory, gaps and requests are the
same as before. Six tests cannot pass on this computer and run in CI only.

`facade/organizations.py` and Macie waited until the count of inherited lines ignored plain import lines and the signature of `fetch_all` in `piarun` (E-55).

**Found afterwards:** three tests that read all files of a folder no longer saw the moved modules: whether a failed list leaves a gap, text files without a named encoding, and the product name in requests. They read both
packages now. The moved modules pass all three.

**Limits:** no collection record exists for the own services, because ticket 104 recorded the 27 others. For them the proof is the comparison of the code and their tests.
