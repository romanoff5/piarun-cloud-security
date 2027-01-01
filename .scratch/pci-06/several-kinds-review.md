# Independent review of ticket 111

2026-12-30, asked for by the owner (E-79). By a separate agent that did not know the work before, read-only. It ran 6,000 random synthetic statements through the engine with the old and the new rule, tried 14 deliberate faults in a copy, and compared the texts with pages of AWS. **Verdict: accept after fixes. No blocker.** It is no review by a person. Findings 1 to 3 were "important", 4 to 8 "minor".

| # | Finding | What was done |
|---|---|---|
| 1 | The remediation asked who relies on the other actions only, and then let the reader remove the whole statement. Somebody who only reads could lose access | The writer changed it: first everyone who relies on the statement, for any action |
| 2 | The rationale had 1,183 characters, the longest of all AWS rules | The writer cut it to 616, with two examples |
| 3 | E-79 and the progress notes did not say that a ruleset without `s3-bucket-world-policy-star` has no finding for `s3:*`, and one sentence in the table contradicted it | Said in all three places. The behaviour is that of way 1 and stays |
| 4 | "Saved exceptions are not widened" is true only for entries with a key. An old entry without a key can hide the new finding at its position | Said in E-79, the progress notes and the [table](../../docs/pci/PCI-06/S3-OTHER-ACTIONS.md#statements-with-actions-of-several-kinds). Such an entry is listed as uncertain, as before |
| 5 | Five test lines were longer than 127 characters | Shortened |
| 6 | That `s3:?*` does not count as every action was written down in ticket 109 only | In the table, and a test |
| 7 | The test for exceptions from before made its entries with the new code | It has an entry written down as the version before this ticket stored it |
| 8 | Ticket 35 called this ticket done before it was | Both say so only now |

**Confirmed by the review:** among the 6,000 statements, no insecure or unknown one became secure; the other five findings are the same; `star` and `other` never report the same statement; no exception for a neighbour hides more; all 14 faults were caught; only the expected records changed; nothing of Azure, Google Cloud or Kubernetes is touched; ticket 109 is not done in passing. **Limits that it names:** the renewed records of evidence hold no insecure item for this rule, so they do not show the new behaviour; and wildcards are compared with an answer from outside for `s3-bucket-world-policy-other` only.

**Second look, the same day: accept.** Seven findings were settled, and the eighth with the status of this ticket. It asked for four small changes of wording in this file and in the table; they are made and were not reviewed again.

**Not checked by it:** the full tests, the CI, the inherited lines, a real account, how the report looks in a browser, the 18 actions one by one, and the separation of the writer beyond its notes.
