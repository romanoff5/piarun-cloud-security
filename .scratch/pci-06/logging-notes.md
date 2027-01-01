# Notes for ticket 36, batch 1

Ten files with the fields that `given/36/` does not have. Four of them also have one repaired field from there, see the next section. `cloudtrail-no-logging` has no remediation in `given/36/` and the table does not mention one; I wrote it, because the requirement asks for every field that is not given.

## Corrections after the first version

Five files changed. The other five are as they were.

| File | Change |
|---|---|
| `cloudformation-stack-with-role` | `conditions`: only `["this", "withKey", "iam_role"]`. The table was corrected: a role is insecure whatever the entry holds |
| `cloudtrail-duplicated-global-services-logging` | `conditions`: `["this", "withoutKey", "scout_link"]` instead of the two `withKey` questions, so an absent entry in a trail that is no link is unknown. `remediation`: added ", which only single-Region trails allow" |
| `cloudtrail-no-global-services-logging` | `remediation`: added "in US East (N. Virginia)" |
| `cloudtrail-partial-data-logging` | `remediation`: added the first sentence, about a trail that is stopped. No longer valid, see the next section |
| `cloudwatch-alarm-without-actions` | `rationale`: added ", unless a rule in Amazon EventBridge reacts to the change of state." |

One file has two corrections, so there are six. In the four given texts every other word is as in `given/36/`; a script made them from there.

Answers: question 1 is settled by the new table, question 2 with yes. Question 4, about selectors for reads or writes only, goes to the scanner. Question 3 needed no change of a file. The questions stay below as they were asked.

## `cloudtrail-partial-data-logging` written again

Only this file changed. Its outcomes change on purpose (E-81). What other sections say about its text, its condition and its repaired remediation is about older versions.

- **Conditions.** No link, `IsLogging` and `DataEventsEnabled` are `true`, `wildcard_data_logging` is `false`. One value that makes the trail secure is enough, also if another one is unknown.
- **Remediation.** Made from the given text with one addition: ", and to all read and write calls". The sentence about a stopped trail is gone.
- **References.** `filtering-data-events` is new, `cloudtrail-turning-off-logging` is out.
- **Checks.** Own evaluator: 192 cases, no difference from the new table. These are all 64 combinations of `true`, `false`, `null` and absent for the three fields, each without a link, with one, and with `scout_link` set to `null`, which counts as a link because the entry is there. Exactly one combination is insecure. Nothing ran in the engine of the product. No six words in a row match 1023 AWS pages, the requirements or the other rules, and no other rule has the title.

**One question for the scanner, which does not hold up the rule.** From 18 January 2027, AWS delivers S3 Lifecycle events and S3 authentication failure events to trails that log S3 data events, and charges for them. AWS shows how to exclude them with `NotEquals` on `eventSource`; for Lifecycle events it says that all S3 data events started by users are still logged. Does `wildcard_data_logging` stay `true` for a trail with such a filter? If not, trails that follow this advice are reported. The page also allows filters on `eventType`, `userIdentity.arn` and `sessionCredentialFromConsole`, which narrow a selector without naming a call. The text covers these only loosely with "a few calls".

## Open questions of the first version

1. **`iam_role.id` in `cloudformation-stack-with-role`.** The guide says that a path that ends in `id` gives the name of the entry, and RULE-FORMAT.md says that `id` means every entry of an object. The field of the role is itself called `id`. I wrote `["iam_role.id", "lengthMoreThan", "0"]` and mean the value of this field. If the engine reads the name `iam_role` there, a role whose `id` has no value is insecure and not unknown. If it reads all entries, no stack is reported. Please run the three rows of the table in the engine first. I found no other exact way to ask: `["iam_role", "withKey", "id"]` is safe to read, but also calls a role with `id: null` insecure.
2. **Absent fields in `cloudtrail-duplicated-global-services-logging`.** The table names only `null` as unknown, and the common section says that an absent entry of a trail is secure. So a trail that is no link and lacks `IsLogging` or `IncludeGlobalServiceEvents` is secure in my condition. If the status of a trail was refused, `IsLogging` may be absent. If that has to be unknown, replace the two `withKey` questions by `["this", "withoutKey", "scout_link"]`.
3. **`recorders_count` in `config-recorder-not-configured`.** `DescribeConfigurationRecorders` without arguments returns only the customer managed recorder. If the number comes from such a call, recorders that belong to a service, such as AWS Security Hub, are not counted. The title says "was found" for this reason and because the list can be `partial`. Is that how it is read?
4. **`wildcard_data_logging`, more causes than three.**
   - A trail with selectors for something else only, such as DynamoDB tables, is also `false`. The text covers it with "its selectors leave out buckets and functions".
   - A trail that names every existing bucket one by one is `false` too, although it records all object events today. For this rare case the title says too much.
   - The requirement does not say whether a selector that records only reads or only writes counts as full coverage.

## Given texts that a source contradicts or limits

The first four rows were repaired later, see above. The first version left all of them unchanged.

| File, field | What it says | What AWS says |
|---|---|---|
| `cloudtrail-no-global-services-logging`, remediation | Turn on `IncludeGlobalServiceEvents` on one single-Region trail | Since 22 November 2021, that works only for a trail in US East (N. Virginia). Elsewhere the rule turns secure and the events are still missing. The rationale says it |
| `cloudtrail-duplicated-global-services-logging`, remediation | Turn off `IncludeGlobalServiceEvents` on the other trails | A multi-Region trail must have it on, so this works for single-Region trails only. It also does not end the costs, because the trail still delivers copies of the other management events |
| `cloudwatch-alarm-without-actions`, rationale | Such an alarm tells nobody | A change of its state still goes to Amazon EventBridge as an event, and a rule there can inform somebody. An alarm can also have actions for `OK` or `INSUFFICIENT_DATA`. The text has no full stop at its end |
| `cloudtrail-partial-data-logging`, remediation | Extend the selectors | That does not help a trail that is stopped. It has to be started first |
| `cloudformation-stack-with-role`, remediation | Restrict `CreateStack`, `UpdateStack` and `DeleteStack` | AWS says that everybody with permission for operations on the stack can use the role, so other calls that change a stack, such as `ExecuteChangeSet`, count too. AWS confirms that a role cannot be removed, only replaced |
| Both files about data events, remediation | Data events are charged per event | The pages that I read say that every delivery costs extra. They leave the unit to the price page, which is not an allowed site |

## What I found

- **Single-Region trails and "duplicates".** Two active trails with the setting on do not always record global events twice: a single-Region trail outside US East (N. Virginia) gets none of them. The title and the text therefore say "set to include" and "can be recorded". The field `DuplicatedGlobalServiceEvents` may count such trails.
- **Costs of copies.** AWS charges for further copies of all management events in a Region, not for global ones in particular. The rationale says only that.
- **Restart of a trail.** That the missing time is not added later comes from the requirement. AWS says that recording is suspended, and that events from before the stop can still arrive late. No page speaks about events from the time in between.
- **Event history.** 90 days, management events only, one Region for each search. The pages also name Insights events and network activity events as missing; the rationale keeps to data events.
- **Encryption without a KMS key.** The files use SSE-S3. The same page first says that SSE-KMS is the default; this is the default of the console, and the next sentence is about trails without it.
- **Quiet accounts and new trails.** A trail that was created an hour ago can have no delivery yet. The text says "no delivery within the past day" and not "for a day".
- **Resources of global services in AWS Config.** IAM users, groups, roles and customer managed policies: any one Region that AWS Config supported before February 2022. CloudFront, Route 53, AWS WAF web ACLs and Amazon ECR Public: US East (N. Virginia) only. Global Accelerator: US West (Oregon) only. Aurora global clusters are recorded in every Region with a recorder. The remediation leaves out ECR Public and Aurora to stay short. Home Regions are those of the commercial partition.

## Conditions

- Trails with one field: `withKey` answers for a link, the operator for the value. The same for `wildcard_data_logging`.
- `cloudtrail-no-encryption-with-kms` asks for `scout_link`, because here an absent entry is insecure.
- `config-recorder-not-configured`: a status without a value counts as "none of the three", as the table says. A number without a value is unknown, unless the status is one of the three; the table does not mention this case.
- `cloudformation-stack-with-role` asks only whether the entry is there.
- `cloudtrail-duplicated-global-services-logging` asks for `scout_link` and then for the three values.
- `cloudwatch-alarm-without-actions`: a list that holds only `null` counts as empty. That is how the operator works.

## Checks

- Own evaluator, written from RULE-FORMAT.md: 181 cases, no difference from the tables, also after the corrections. Every row, with absent and `null` entries and with links; for the rules with two or three fields, all combinations. **Nothing ran in the engine of the product.**
- Titles: up to 77 characters, no title used by two rules in `out/` and `given/`.
- Six words in a row: compared with 964 pages of AWS, the requirements, guides, notes and the other rules. No match with AWS or with the requirements. What is left are three plain phrases shared with my own texts: "the trail in the CloudTrail console", "on the page of the trail" and "has to be in the Region of the".
- All 24 addresses in `references` answer with the right page.

## Pages read

All at `docs.aws.amazon.com`, on 2026-12-30. The pages in `references`, and for the facts in these notes:

- CloudTrail: `how-cloudtrail-works`, `cloudtrail-update-a-trail-console`, `cloudtrail-create-a-trail-using-the-console-first-time`, `cloudtrail-delete-trails-console`, `best-practices-security`, `API_CreateTrail`, `API_UpdateTrail`, `API_PutEventSelectors`, `API_StopLogging`
- CloudWatch: `Create_Composite_Alarm`, `API_MetricAlarm`, `API_PutMetricAlarm`
- AWS Config: `how-does-config-work`, `1-click-setup`, `gs-console`, `API_DescribeConfigurationRecorders`
- CloudFormation: `API_DeleteStack`, `API_Stack`
