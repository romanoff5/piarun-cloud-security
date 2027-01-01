# PCI-10A.20–30: follow-up review and reconciliation with `main` (2027-01-01)

The [remediation record](remediation-acceptance.md) asked for an independent follow-up. The remediation was written with OpenAI Codex. This review was done
with Claude Opus 5.6, which wrote none of it. Under the [programme charter](../pci-programme/spec.md) it is preliminary: it does not replace [PCI-10A.15](issues/15-review.md).

## Reconciled state

`ticket-58` at `beb717e33` was merged with `origin/main` at `3938b3289` in `52b0b3a74`, without conflicts. Outside the Kubernetes files the branch
then differed from `main` only in two lines of `MODERNIZATION_PROGRESS.md`.

## Review of the remediation

Read: the whole difference `4502d9ac7..beb717e33` of `piarun/`, 34 files. The question was whether missing or uncertain evidence can end as "secure".
No such path was found.

| Area | Result |
|---|---|
| Label coverage, .20 | An uncovered key ends as unknown, also in the namespace, admission and policy selectors. A known mismatch still decides |
| Violations and versions, .21, .22 | Known violations come before the version. "Secure" still needs the supported version or the confirmed CSI volume |
| Roles and identities, .23, .24 | Conditions are combined within one role and the scope of its binding. Approvals name one exact binding |
| Load balancers, .26 | Without a policy only a range that covers every address is flagged; everything else is unknown |
| Retries, .27 | One budget per scan, three attempts, fixed messages. Denied, expired and prohibited reads are not repeated |
| Approvals, .28 | A partly approved workload stays flagged. A controller counts only with the same namespace and UID from a complete list |
| Report candidates, .25, .29 | Tests only. They are not in the product and were not reviewed line by line |

## Provenance

`tools/pci_inherited_lines.py check --base origin/main` ran on the Kubernetes files for the first time: 59 production files changed, 0 problems.
`tools/pci_rule_texts.py`: 0 problems. The reviewer opened no inherited Kubernetes adapter, rule, template or fixture.

## What the reconciliation found

1. **SDK version.** `main` pins SDK 36.0.3 for Python 3.14. The adapter accepts 37.0.3 only, so 24 tests failed with the versions of the CI.
   `2d0677cce` pins 37.0.3 and its five new dependencies on this branch. No known advisory for the 162 pinned packages. The existing adapter uses the
   same pin, so this commit reaches `main` only with the integration. Python 3.11 cannot have this SDK, because of its older `python-dateutil`.
2. **Twelve audit findings without a disposition**, K8S-16 to K8S-27. One gave a false secure result. See [PCI-10A.31](issues/31-valid-declarations.md).
3. **No production source of evidence**, audit finding K8S-01. The owner decided on 2027-01-01 to filter inside the scanner, and
   [PCI-10A.32](issues/32-scanner-filter.md) does it. It has not been reviewed independently yet.

## What still blocks the integration

Under the 2027-01-02 owner decision, inactive source integration into `main` is separated from production activation:

### Source-integration blockers (before inactive merge into `main`)

1. The unresolved licence question of the [compatibility matrix](compatibility-v1.md#dependency-licensing-and-advisories): GPL-2.0-only repository code together with the Apache-2.0 `kubernetes==37.0.3` SDK. Dynamic imports, optional dependencies or exclusion from the AWS-only distribution do not by themselves establish licence compatibility.
2. Shared manifest review: `constraints/combined-py314.txt` on `ticket-58` pins `kubernetes==37.0.3` and five transitive dependencies (`aiohttp-retry`, `annotated-types`, `pydantic`, `pydantic-core`, `typing-inspection`); confirm AWS-only wheel/sdist/image exclusion before merging into `main`.
3. Source-integration review of [PCI-10A.31](issues/31-valid-declarations.md), [PCI-10A.32](issues/32-scanner-filter.md), candidate report code of tickets 25/29, provenance/inherited-line accounting, and full offline/cross-provider CI on the exact integration candidate SHA (historical run `53164325896` on `4e28d9ba5` does not cover the 2027-01-02 sync commit).

### Production-activation blockers (after inactive source integration)

1. [Ticket 49](../pci-01r/issues/49-aws-gate.md), the AWS independence gate, is open (after tickets 42, 43, 46, 47 and [48](../pci-01r/issues/48-two-distributions.md)).
2. Registration, CLI, report format, restoration of old reports, formal artifact review and separate owner switch approval: [PCI-10A.14](issues/14-reporting.md) (B), [.15](issues/15-review.md) (B), [.16](issues/16-switch.md).

## Checks

Windows, Python 3.14.4. The guarded selection with 1,195 tests before and 1,223 after PCI-10A.31, with SDK 37.0.3 and the other versions of the CI. Names of the
tests are the same with three hash seeds. Architecture ratchet, import boundaries, ledger, rule texts, inherited lines, advisories. The offline browser check with
Chromium 153.0.8010.12 and the private wheel with 130 entries. The full suite runs on GitHub only. No cluster, cloud or credential was used.

Offline CI on GitHub, Linux and Windows, full suite and every gate: [`2d0677cce`](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53154237137) with the SDK pin,
and [`fcde574a5`](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53155760316), which contains PCI-10A.31 and `main` at `10e2a9d1c`. Both passed.

[`0794b5a2a`](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53161105806), with PCI-10A.32 and `main` at `2cdcf4d86`: Windows passed. On Linux all
10,405 tests and every other gate passed, but the lint gate failed on the record of inherited lines: PCI-08 has 955, and the record says 957. That comes from
`main`, whose [own run](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53160741565) fails with the same line. This branch changes no inherited line.
The gate stops there, so the checks of rule texts and of compared rules ran on the owner's computer only, and passed. `51401d383` on
`main` repairs the record, see [ticket 44](../pci-01r/issues/44-report-server.md#correction-of-the-record-of-inherited-lines-2027-01-01). The branch contains it:
[`4e28d9ba5`](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53164325896) passed on Linux and Windows, with 10,405 tests on each and every gate.
