# PCI-10A.29 — Store report evidence once

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.13](13-engine.md), [PCI-10A.25](25-exception-identity.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). Source: independent audit of `ffa7d4527`, finding K8S-14 (Medium).
Rechecked on `4502d9ac7`.

## Problem

The [report candidate](../../../tests/pci_10a_schema1_candidate.py) writes the complete evidence into every item. For 6,000 Pods and 80 policies
the audit measured:

| Part | Size |
|---|---|
| Inventory | 1.57 MiB |
| Schema 1 view without the candidate | 22.07 MiB |
| Candidate, complete payload | 82.36 MiB |

The 174,085 items contain only 270 different evidence values. The payload exceeds the 45 MB reference in the
[readiness record](../pre-gate-readiness.md#synthetic-resource-and-report-measurements). The fixture has one container per Pod, so real reports
would be larger. A prototype that stored each subject and each evidence value once needed 13.2 MiB for all items and lost no row.

## Scope

- Write a new version of the candidate field with three tables: subjects with their UID, API version and profile; evidence values; and one row
  per item that refers to them.
- Keep every item, including secure and not applicable ones. Do not truncate, sample or summarise.
- Keep the schema 1 view for older readers. Avoid repeating in `observations` what the rows contain, as far as the unchanged schema 1 reader
  still gets correct results and counts.
- Sort all tables, so that equal results give equal bytes.
- Validate on reading: unknown references, unused or duplicate entries, and rows that disagree with the schema 1 counts are errors.
- Extend the measurement script with a fixture of three containers per Pod and with controller templates.

## Out of scope

The production report format, SQLite, compression, the viewer and removal of schema 1 fields. They follow after
[ticket 49](../../pci-01r/issues/49-aws-gate.md). The speed of NET-03 and NET-05, which the audit report describes in section 8.

## Acceptance criteria and required tests

- Reading returns exactly the written items for all four outcomes, exceptions, unnamed members and hostile text.
- The 6,000 / 80 payload is below 45 MB. Record the size, write time and read time, also for the new fixture.
- The unchanged schema 1 reader still reads the finding, its status and its counts.
- Each malformed table listed above is rejected.
- Two writes of the same results, and of the same results in another item order, are identical.

## Compatibility and rollback

The candidate exists only in tests. No report uses it. Revert the commit to roll back.

## Definition of done

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and the [execution plan](../execution-plan.md). Work offline with synthetic data.
Do not reuse inherited implementation, add permissions or integrate into `main`. Record changed files, sources, provenance, test commands and
results, residual gaps and the commit SHA. Mark done only with evidence.

## Acceptance evidence

The v2 candidate retains a subject table, an evidence table, and every item row, including exact member and exception state. The old
v1 candidate still reads. The shared schema 1 reader preserves counts, status and finding paths. The detailed v2 reader rejects unknown
and unused table entries, duplicates, incompatible counts and ambiguous versions. The guarded report selection passed 69 cases,
including 17 compact-candidate cases. The new cases exercise both data-only codecs, hostile text and stable exception identity.

| Pods / policies | Candidate | Containers per Pod | Collect | Assess | Write | Read | Size | Items |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1,500 / 20 | v2 | 1 | 0.66 s | 2.87 s | 1.86 s | 3.13 s | 8.20 MiB | 43,525 |
| 6,000 / 80 | v1 | 1 | 0.81 s | 18.15 s | 4.51 s | 11.93 s | 84.07 MiB | 174,085 |
| 6,000 / 80 | v2 | 1 | 1.08 s | 20.01 s | 5.15 s | 7.89 s | 32.99 MiB | 174,085 |
| 6,000 / 80 | v2, 90 templates | 3 | 0.92 s | 25.40 s | 15.27 s | 16.78 s | 51.90 MiB | 383,575 |

These are Windows Python 3.14.4 single runs with SDK 37.0.3. The standard v2 payload is below the 45 MB reference. The larger
fixture informs the later production report budget. Chromium 153.0.8010.12 and the private 124-entry installed wheel both passed.
Run the [guarded scale script](../measure-projected-assessment.py) with `--candidate`, `--inline`, or `--candidate --multi`.
