# Independent review of ticket 109

2026-12-30. By a separate agent that did not know the work before, read-only. It ran 6,000 random synthetic statements through the engine before and after, compared them with an answer of its own, asked 240,000 questions about IAM, STS, SES, SNS and SQS, tried 11 deliberate faults, and calculated the checksum of the table from the page of AWS. **Verdict: accept after fixes.** It is no review by a person. Findings 1 to 3 were "important", 4 to 9 "minor".

| # | Finding | What was done |
|---|---|---|
| 1 | Ordinary bucket policies took 30 to 50 times longer, and one policy made on purpose 11 to 15 seconds. No gate saw it, because the synthetic account of the budgets has no bucket policies | The names that a pattern fits are worked out once. Measured with the scripts of the review: 1.1 s before and after for 300 buckets, and at most 1 s for its worst policy. A test counts the comparisons |
| 2 | A ruleset of a user without `s3-bucket-world-policy-other` or without `s3-bucket-world-policy-star` can lose the last finding of a statement, and no document said so | Said in the ticket, the progress notes and the [table](../../docs/pci/PCI-06/S3-OTHER-ACTIONS.md#statements-with-actions-of-several-kinds). The question to the owner said that each statement keeps at least one finding, without this limit; the owner was told afterwards |
| 3 | The ledger of the operators said that no session with inherited rules had touched them | Corrected, with the source of the change |
| 4 | Two line numbers in the ledger of the rule had moved | Corrected |
| 5 | The document of the table said wrongly when it is read | Corrected |
| 6 | `containActionBesides` guessed if a rule names nothing to compare with | It is unknown now, with tests |
| 7 | One of 11 faults was not caught: `NotAction` with a name that AWS does not have, for every action | A test |
| 8 | The name of a test promised that it notices a review that is overdue | Renamed. The review is a documented date and no build breaks because of it |
| 9 | The status of the ticket was old | Done with this review |

**Confirmed by the review:** no difference from its own answer; no wrong, lost or unapproved finding with the entries of `default`; nothing unknown became clean; the other services answer as before; without the file of the table the check is incomplete and not passed; the moved code is unchanged; the text of the rule is true for what it flags.

**Second look, the same day: accept.** All nine findings were settled, with the same outcomes as in the first look, and nothing was lost when the branch was moved onto `main`. It asked for two corrections of the records, in this file and in the ticket; they are made and were not reviewed again.

**Not checked by it:** the full tests, the CI, a built package, a browser, a real account, the separation of the writer beyond its notes, the pages of AWS for what the text says about replication, `CreateAccessPoint` and `TagResource`, and the numbers of 1,591 patterns and 3,010 statements in the ticket.
