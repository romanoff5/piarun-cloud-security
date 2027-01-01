# 131 — The commit that a run by hand compares with

Status: done
Phase: PCI-03, correction. Size: S. Blocked by: nothing. Follows from the [correction of ticket 44](44-report-server.md#correction-of-the-record-of-inherited-lines-2027-01-01).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Before and after

`offline.yml` tells `tools/architecture_ratchet.py` and `tools/pci_inherited_lines.py` which earlier commit to compare with. For a run that is started by hand:

| | Before | After |
|---|---|---|
| Branch | Its parent commit. A violation from an earlier commit of the branch was not reported | The commit where the branch left `main` (merge base) |
| `main`, or a branch without a commit of its own | Its parent commit | The same, and a notice says what the run does not check |

Push and pull request are as before. Both tools are unchanged.

## Decisions

- **`main` keeps the parent commit.** Its merge base with `main` is the commit itself, so nothing would count as changed and the check would always pass. The run of the push has already compared the whole
  push, and "Re-run" on it uses the same commits again. A run by hand does not replace it.
- **The history is fetched without files into a repository of its own.** The merge base needs all commits, and the checkout has one. With a filter in the checkout itself, Git would load missing
  files later, and the gates have no network. From there the checkout gets the one commit with all its files, as for a push.
- No common commit with `main` stops the run.

## Evidence

The step was taken from the workflow before and after the change and run as it is, in checkouts of depth 1 from a disposable server. Then both gates ran. Windows, Git 2.49.0, Python 3.14.

| Branch | Before | After |
|---|---|---|
| The real `ticket-44` at `bc1eb1e77` on `10e2a9d1c`, five commits after the one with the stale record | passes | **fails**: PCI-08: 955 inherited lines, recorded 957 |
| The same with the record corrected at the end | fails by mistake | passes |
| Inherited lines removed without a new record, then three other commits; `main` went on | passes | **fails**: PCI-09B: 7933, recorded 7941 |
| A raised baseline, then three other commits; `main` went on | passes | **fails**: the baseline was raised from 200 to 250 |
| Four clean commits | passes | passes |
| `main` | passes | passes, with the notice |

`tests/test_ratchet_base.py` keeps both decisions in the workflow. Tests may not start Git, so it reads the text only. actionlint 1.7.12 accepts the workflows; 88 tests of
four files pass with Python 3.14, and both ratchets pass against `origin/main`.
The [full CI, started by hand](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53172467015), passed at `3d8757700` on Linux and Windows, 9,321 tests each. Both compared with `86a8a2b8b`, the newest commit of `main`.

## Limits

- A run of `main` by hand still does not find a violation that is older than its last commit.
- The branch of that run had one commit, so its parent and its merge base are the same. Only the disposable clones show the difference for longer branches.

## Rollback

Revert the commit; nothing else depends on it.
