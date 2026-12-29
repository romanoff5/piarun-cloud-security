# PCI-10A historical external-contract inventory request

Status as of 2026-12-29 is **fulfilled by the [independent review handoff](historical-compatibility-inventory.md)**. This request implements the
[programme charter](../pci-programme/spec.md) requirements for compatibility, independently specified behavior, retained Piarun work,
recorded provenance and rollback. The handoff is an input to [PCI-10A.02](issues/02-coverage.md) and its
[historical disposition](historical-disposition-v1.md).

## Reviewer submission

Supply a versioned Markdown or structured inventory for a named historical release and exact Git/artifact SHA. Include author, date,
release/platform scope, declared sources, synthetic observation procedure, and unresolved items. Each row needs a stable record ID and
evidence references to public contracts, sanitized synthetic observations, or an applicable independent Piarun provenance record.
Provide facts about the external interface and behavior. Keep inherited source, rule expressions, rule descriptions, templates, fixtures,
customer reports and credentials out of the implementer handoff. Any reviewer reproduction must use authorized offline inputs and the
repository's offline guards. The repository's [general external contracts](../../docs/pci/EXTERNAL-CONTRACTS.md) describe common
surfaces and do not establish Kubernetes-specific behavior or historical mappings.

| Record type | Required fields per row |
|---|---|
| `rule` | Exact published rule ID, service/ruleset/profile, release range, externally observed applicability and outcome semantics in original reviewer wording, observable item identity/evidence shape, exception relationship, reproducible synthetic observation reference. Distinguish aliases and parameterized IDs. |
| `cli` | Entry point or supported callable, command/subcommand, flags and aliases, argument type, default or required status, precedence, output/error and exit code contract, supported credential/context-selection mode, version range. Record verified behavior and unsupported combinations. |
| `result` | Schema/version, format and reader (including schema 0 or schema 1 where observed), provider/account/service/resource identifiers, item and comparison keys, field types/defaults, collection-gap status, file and export compatibility, and independent synthetic observation reference. Include old reports lacking current status fields if observed. |
| `exception` | Historical service/rule/item path/key, how it is matched and interpreted, effects on findings/counts/comparison and a synthetic expected result. Identify path-only or positional forms, collisions, and any unmappable case. |
| `independent` | Independently authored Piarun behavior, applicable external contract, approved provenance/ledger reference, ownership and tests or observed evidence supporting retention. Mark uncertain provenance separately. |
| `capability` | Externally observable capability and platform/version applicability, evidence of behavior, associated rule/CLI/result/exception row IDs, constraints and identified evidence gaps. |

For `rule`, `exception` and `capability`, add proposed coverage IDs when equivalence can be reviewed. Record one disposition per legacy
contract using the specification's retained, changed, replaced, redundant, obsolete, unsupported or retired categories. Give the rationale,
confidence and evidence, impact on stable IDs/exception meaning/comparison, compatibility action, migration and rollback, and owner decision
if equivalence or impact is unresolved. The reviewer may flag an individually identified row pending owner decision without supplying inherited
rule expression. Preserve the old ID/exception meaning only where the new observable behavior is equivalent. Irreversible migrations and
retirement belong to later tickets and approval.

## Acceptance boundary

- The deliverable must identify the reviewed release and applicable surface coverage, associate each historical rule and exception contract
  with a supported mapping or explicitly named owner decision, and record unresolved compatibility and provenance for later implementation.
  Counts, where useful to show inventory completeness, are never coverage targets for the new capability.
- The previous PCI-10A.02 checkpoint lacked a separate inventory. An independent reviewer produced the handoff in a detached worktree
  against `bcf4cf857e4d0ee1555a280141e5085314a60db6`. The branch retains only the sanitized inventory and the planning disposition.
  Runtime equivalence and applying migrated exceptions remain later, separately approved decisions under the [execution plan](execution-plan.md).
