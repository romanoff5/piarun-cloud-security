# Independent review of X-98

2026-12-30, asked for by the owner (E-78). By a separate agent that did not know the work before, read-only. It read the change, ran 715 tests of the files concerned and own synthetic policies through the engine (1,576 patterns of actions), and compared the texts with pages of AWS. **Verdict: accept after fixes. No blocker.** It is no review by a person.

| # | Finding | What was done |
|---|---|---|
| 1 | A statement with an action of the four kinds and others has the finding of that kind only, and this was not written down | Written down in the [table](../../docs/pci/PCI-06/S3-OTHER-ACTIONS.md) and in X-98; [ticket 111](../pci-01r/issues/111-s3-statements-of-several-kinds.md) for the owner. Not changed here, because E-77 decided it |
| 2 | A test for statements without actions asked one rule only instead of all | The old test is back, the new case is a test of its own |
| 3 | The evidence for `PauseReplication` and `InitiateReplication` was not complete | Both sources are in the table and in [ticket 110](../pci-01r/issues/110-s3-actions-not-confirmed.md); the status stays "Not confirmed" |
| 4 | "No finding" for an action that AWS does not have contradicts S3 Block Public Access | [Ticket 109](../pci-01r/issues/109-wildcards-of-actions.md), X-99 and the table say so; "no finding" is no goal any more. The rule has none for such a name today |
| 5 | Two sentences of the rationale claimed too much | The writer added that versioning is needed, and that the key and the ID of the upload have to be known |
| 6 | The recorded number of inherited lines goes up, which was said in one place only | Before and after are in E-78 and the [ledger](../../docs/pci/ledger/x98-s3-other-actions.json) too |
| 7 | X-99 described the patterns too narrowly | Every wildcard before the part that tells the kind; examples added |
| 8 | A test was silent about a known error | It names X-99 and ticket 109 |
| 9 | `Allow` with `NotPrincipal` cannot be decided | X-100 and [ticket 112](../pci-01r/issues/112-allow-with-notprincipal.md). It was so before |
| 10 | The list of actions gets old | In the table and in ticket 109, with a date |
| 11 | Gaps in the table: a stronger page for `AbortMultipartUpload`, `iam:PassRole`, other kinds of resources | Added |
| 12 | The ledger explained the way from 34 to 6 lines only in part, and two answers of the engine were missing | Added there and in the [notes](other-actions-notes.md) |

**Confirmed by the review:** the six lines and where they come from, that the entry allows them once and no six more later, no other inherited text, the list of 18 as far as the pages were read, and that among the tested patterns, with everyone as `Principal`, no open statement with one of the 18 was left without any finding or reported by two groups of rules.

**Second look, the same day:** eleven of the twelve were settled, and again accept after fixes, without a blocker. Number 9 was not: X-100 and ticket 112 called `Allow` with `NotPrincipal` open to everyone, but AWS says only that it is not supported. Both say so now. Also corrected: two line numbers in the ledger, which had moved with the new reference; the pages of AWS FIS, which the reviewer read in the meantime; three wordings in X-99, in the table and in E-78; and this file, which was more favourable than the review. **These last corrections were not reviewed again.**

**Not checked by it:** a real account, whether Amazon S3 accepts a policy with each action, the full tests, the CI and the complete comparison of rules, how the report looks in a browser, the API pages for `RestoreObject` and `UntagResource`, and the separation of the writer.
