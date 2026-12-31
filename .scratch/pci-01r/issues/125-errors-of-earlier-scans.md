# 125 — All providers: the errors file belongs to the results beside it

Status: done
Phase: PCI-07. Size: S. Blocked by: nothing. Started by the owner on 2026-12-31 (E-101).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Before and after

[X-120](../../../docs/pci/PCI-02/DISAGREEMENTS.md), file `scoutsuite-results/scoutsuite_errors_NAME.json`, see the [contract](../../../docs/pci/EXTERNAL-CONTRACTS.md#files-of-a-report).

| Run under a name that has an errors file | Before | After |
|---|---|---|
| New scan without errors | The file of the earlier scan stays | An empty list |
| New scan with errors | Its own errors | The same |
| `--update` without errors | The file stays, also errors of services that were read again | Errors of services that were not read again |
| `--update` with errors | Only the new ones; those of the services taken over are lost | Both |
| `--local` | The file stays, or only the new errors | All earlier ones, and new ones |

A first scan without errors has no file, as before.

## Decisions

- **No file is deleted.** X-120 was left open because a repair would delete a file of the user. An empty list says the same, and a scan with errors replaces the file in any case. The user is asked before it, as for every other file, unless `--force` is set. Who tests only whether the file exists has to look into it now.
- **`--update` and `--local` keep what is still true.** Their results depend on data of an earlier scan, and so do its errors. In the recorded scan `update`, where X-120 was found, the old error was right: the service that it names was taken over with its gap.
- An earlier error that this run logs again is listed once.
- An earlier file that is not readable stays as it is if there is nothing new to write. Otherwise the new errors take its place, as before.

## Limits

- An earlier error without a service stays after `--update`, because nobody knows what it belongs to.
- The report never showed this file, and the gaps in the results are the reliable source. They did not change.

## Rollback

Revert the commit.
