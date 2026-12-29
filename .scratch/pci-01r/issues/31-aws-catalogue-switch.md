# 31 — AWS service catalogue and switch

Status: done
Phase: PCI-05. Size: M. Blocked by: [30](30-aws-preprocessing.md), [28](28-aws-collectors-logging.md), [29](29-aws-collectors-messaging-compute.md), [24](24-move-local-aws-modules.md).
Approval: with the phase, and owner, 2026-12-29 (E-65).
Requirement: [what the catalogue and the provider have to do](../../pci-05/catalogue-requirement.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-26](../../pci-05/spec.md) (E-47):** 757 of 1,251 lines of the service list and `metadata.json` are inherited. Where this ticket says otherwise, the plan applies, also for the way back.

## Goal

The new adapter becomes the default.

## Scope

- Service list, metadata, preflight and the read-only policy from one declaration.
- Both adapters side by side over all synthetic accounts.

Not in scope: a scan of a real account. It needs separate approval.

## Tests

- Complete comparison; policy actions before and after.

## Acceptance

- The policy did not grow.
- Adding a service needs clearly fewer than the 47 files of today; the number is recorded.

## Rollback

Revert the commits, or install an earlier revision with [scripts/select-scanner.ps1](../../../scripts/select-scanner.ps1). No second implementation stays in the code (E-50). Saved reports are read by both.

## Result (2026-12-29)

- **One catalogue:** [piarun/providers/aws/catalogue](../../../piarun/providers/aws/catalogue/__init__.py). Each of the 53 services has a file with its place in the menu, its names in the SDK, its operations with their IAM actions, and how the preflight asks.
  `classes.py` names the collector and the facade, because the package allows no import by name. A test compares both. From the catalogue come the services of a scan, the menu of the report, the preflight, the published policy, and the services that a gap concerns.
- **The scanner uses it** without an option. `provider.py` and `services.py` of AWS are written anew and only connect the catalogue with the base that all providers share.
- **Gone:** `metadata.json` with 17 lists of callbacks whose steps ticket 30 replaced, `policy_actions.json`, the tables of the preflight and the coverage matrix, the table of facades, the 124 imports in the bridge, and `aws/facade/utils.py`, which DigitalOcean only imported.
- **Own code moved:** ECS, SageMaker and the detection of secrets are in `piarun`. The program hands them its 87 patterns, which are inherited and stay with the shared base.

| Compared | Before | After |
|---|---|---|
| Services, their order, collectors and facades | 53 | The same, by [a record of the old program](../../../tests/data/aws-catalogue.json) |
| Operations, IAM actions, policy files | 319, 310, 2 | The same. `docs/aws-policy/*.json` did not change in this batch |
| Operations that the preflight asks, skips, or asks with parameters | – | The same |
| Results of 15 kinds of scans | – | Every key is the same but `metadata` |
| Requests of the record in one scan of 27 services | 807 | 807 |
| Time with 50 ms for each request, three runs | 8.6 (8.4-11.0) s | 8.5 (8.3-10.2) s |

- The [first record](../../../docs/pci/PCI-02/BUDGETS.md#collection-of-aws) had 703 requests in 9.4 s. The difference of 104 requests is older than this ticket: since ticket 105 second pages are read.
- **Changed on purpose:**
  - `metadata` in the results has no `callbacks` and no `no_exceptions`, and every resource names `cols`. No page, script or tool reads the difference. Saved reports keep theirs.
  - One list of names in place of three. A gap under `account`, `identitystore`, `resourcegroupstaggingapi`, `sso-admin`, `logs` or `elasticloadbalancing` leads to its service everywhere, also in the coverage matrix and the export.
  - A private collector that does not load ends the start with its error. Before, the public one was used without a word. Private facades did this already.

### Files for a new service

Measured with Transfer Family in a disposable copy: it was collected, shown and part of the policy.

| Files | Number |
|---|---:|
| Registration: its file in the catalogue, and `classes.py` | 2 |
| Facade, collector (3 files), page of the report | 5 |
| Written by a tool: the policy | 1 |
| Records and tests that name every service: `provider-catalogs.json`, `test_aws_facade.py`, a ledger entry, a test of its own | 4 |
| **Together, without rules** | **12** |

Rules add one file each, both rulesets and `rule-fixtures.json`. The 47 files of `a216892c6` were for two services with 13 rules, three documents and seven places of registration. The same change needs 43 now: the seven places became three, two of them new files. **Most of the 47 were never registration.**

### Inherited lines

- PCI-05 had 1,789 at the start of this ticket. 822 are replaced or deleted.
- 934 are the base that all providers share: eleven files, among them `is_throttled` in `aws/utils.py`, which only that base calls. By decision A they are counted for PCI-11. **They are not replaced.**
- **33 were left.** 24 are names and signatures of the classes that connect AWS with the shared base, such as `class AWSProvider(BaseProvider):`; 1 is an import in the bridge; 8 are braces and the field `source` of the lists `aws-in-us.json` and `aws-in-ec2.json`. The interface leaves no other form, and they were not turned into something else to make the number 0. The owner decided on 2026-12-29 (E-66) to count them for PCI-11 as well. PCI-05 has 0 by this and not by new code; PCI-11 has 967, and the total stays 50,600.

### Found and not repaired

The author of the requirement names them in its [section 8](../../pci-05/catalogue-requirement.md#8-odd-or-unclear-open-questions). They are older than this ticket, and most are in the shared base.

- `codebuild` is collected and its rules run, but the menu has no entry for it.
- Several menu entries have no page, among them those of Network Firewall. Found by comparing names and not tried in a browser.
- `--services` together with `--local` is ignored, with the wrong message that the service does not exist.
- 52 of 57 STS requests of a scan ask for the same partition.
