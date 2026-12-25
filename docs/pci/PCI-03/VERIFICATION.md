# PCI-03 Verification

2026-12-25, asked for by the owner (E-34). **State: running. The results of the published commit follow in the next commit.**

## Inherited lines

An engineering indicator of the migration. It proves neither independence nor anything about a licence.

| Number | Lines | What it is |
|---|---:|---|
| Audited | 58,107 | Commit `f8b62485e`, as published by PCI-01. Counted again with the present rules: the same, file by file |
| After changes of the method | 57,871 | Audited number minus 236 lines of a licence text. **An arithmetic step. No commit ever had this number, and no code was replaced by it** |
| Now | 57,802 | Counted |

The 236 lines are `ScoutSuite/output/data/inc-scoutsuite/licenses/GPL-2.0.txt`. This file did not exist at the audit; `938aea89f` added it later so that every report carries the licence. The change of the
code is therefore larger than the 69 lines between the last two rows:

| Step | Lines |
|---|---:|
| Audited | 58,107 |
| Inherited code that repairs removed or rewrote | -331 |
| Inherited code that repairs moved or repeated | +26 |
| Licence text added to the reports | +236 |
| Licence text counted as text of the Free Software Foundation | -236 |
| Now | 57,802 |

The licence text, all notices and the attribution are still in the repository, in the packages and in every report. Tests check that.

## Negative checks

To be added from the run on GitHub.
