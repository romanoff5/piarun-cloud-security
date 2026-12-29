# 107 — Record of today's rule outcomes

Status: needs-triage
Phase: PCI-06. Size: L. Blocked by: the owner's confirmation of the last open point of [PCI-04](../../pci-04/spec.md#acceptance-of-the-phase).
Approval: owner, 2026-12-29 (E-68), with the [plan](../../pci-06/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Before a rule is replaced, a test knows what it says today, so that a lost finding cannot go unnoticed.

## Scope

- A tool that lets the same engine judge the same synthetic data with two versions of the AWS rule files, and compares what the [plan](../../pci-06/spec.md#comparison-before-and-after) lists: IDs, arguments, levels, items and
  their names, outcomes, status, evidence, marked settings, and the effect of a saved exceptions file. The first version is `c1112d05d`.
- Data: the test accounts, the rule cases and `tests/rule_data`, generated from the conditions of both versions. A rule without data for both answers is named and does not count as compared.
- Rule cases for the inherited rules that have none: the 29 that are kept of the 36 that the default ruleset does not enable (decision A).
- The search for copied text: titles, rationales and remediations against all upstream rules. For the writer it prints the rule ID only.
- A list of conditions that equal the inherited ones.

Not in scope: a change of a rule, ruleset or condition file.

## Tests

- A deliberately changed level, item name, outcome, argument, evidence field and exception each make the comparison fail.
- A copied sentence and six copied words in a row are found; names of services and fields are not reported.

## Acceptance

- Every AWS rule and set of arguments is compared in both directions, or named with a reason.
- Every kept inherited rule has insecure, secure, unknown and not-applicable cases where they apply, each with a source.
- The time of the check is known, and it runs in the CI.

## Rollback

Tests and tools only.
