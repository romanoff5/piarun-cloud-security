# 22 — Provider runtime

Status: done
Phase: PCI-05. Size: L. Blocked by: none.
Requirement: [what the new AWS base has to do](../../pci-05/base-requirement.md). The code is written in a session that has not read the inherited base.
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-26](../../pci-05/spec.md) (E-47):** The new base keeps the names and signatures that own modules use. The old files stay for the frozen providers (decision A of the plan). Where this ticket says otherwise, the plan applies, also for the way back.

## Goal

An independent base for collectors replaces the five modules that most local AWS code needs.

## Scope

- Bounded concurrent work, throttling, paging, regions and partitions, stable identifiers.
- Every failure becomes a gap with service, region, operation and reason.
- Replaces what local modules use from `providers/utils.py`, `aws/facade/utils.py`, `aws/facade/basefacade.py`, `aws/resources/base.py` and `aws/resources/regions.py`.

## Tests

- Denial, throttling, partial pages, cancellation, empty regions, order.

## Acceptance

- No import of inherited code.
- Identifiers are equal to today's for the same input.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.

## Result (2026-12-26)

- **New base:** `piarun/providers/aws/`, seven modules with 413 lines, written from the [requirement](../../pci-05/base-requirement.md) by an agent that has not read the inherited files ([ledger](../../../docs/pci/ledger/pci05-aws-base.json)).
- **Switched:** all 208 AWS modules get it through `ScoutSuite/bridge/aws_base.py`. Only their imports changed, apart from `facade/cloudwatch.py`, which reads its pages with `every_page` and no longer with a private helper.
- **Same results:** the records of 27 services, the joint scan and the default outputs are equal, and no record was written again. The contract tests passed for the old and the new base in the commit of the switch.
- **Same speed:** 810 requests in 10.7 s with both.
- **Own code:** `run_context.py` moved to `piarun/providers`. The old import path is a folder, so that Git and the ratchet recognise the move.
- **Deleted (decision C):** `facade/basefacade.py`, `resources/base.py` and `resources/regions.py`. `facade/utils.py` stays, because the frozen provider DigitalOcean uses it, and so do the shared files of decision A.
- **Review:** the requirement lacked three facts, which were added: a message for an unread list, the outcome of HTTP 401 and 403, and `None` under the name of a child.

**X-17 is repaired** (decision B). If AWS refuses a later page, does not answer in time or sends a malformed one, the pages before it stay in the report, with the same gap. Measured with one scan of all services and all 235 rules in which every second page is refused:

| | Before | After |
|---|---:|---:|
| Flagged resources | 19 | 40 |
| Requests | 206 | 356 |
| Gaps | 48 | 59 |

- **Changed findings:** 11 rules flag 21 resources more: three for certificates of ACM, one each for functions, stacks, file systems, database clusters and SES identities, and three for snapshots and volumes. No finding, resource or gap is gone, and no rule changed its status.
- A timeout gives the same differences. More requests are needed because the details of the known resources are read now.
- Throttling on a later page is still raised to the collector, which loses the pages before it. To change that is a decision of its own.

**The rest of the ticket** came with [ticket 23](23-aws-authentication.md): names, ARNs and the account are in `piarun/providers/aws`, and `facade/base.py` is a new table of 53 services. `aws/utils.py` keeps only `is_throttled`,
which the frozen providers use through `providers/utils.py`. This was missing when the ticket was first reported as done.

**Found by the full CI:** `tools/verify_report_e2e.py` collected in another event loop than its run. The new base registers its tasks with the run, which refuses that. A scan has one loop and is not concerned. The tool uses the loop of its run now.

**Open:** `s3control:GetPublicAccessBlock` without a configuration is counted as a failed request and not as absent, as before. The adjustment for the shared files comes with ticket 31.

**Limits:** Windows and Python 3.14 only, not run on Linux yet. **Rollback:** revert.
