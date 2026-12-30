# Notes: `s3-bucket-world-policy-other`

## What changed and why

- `conditions`: the last question was "none of the kinds `Get`, `List`, `Put`, `Delete`". It is now `not` `containEveryAction` `s3:*`. A statement is reported whatever else it allows, except if it is one for every action. `Effect`, `allowsEveryone` and the list of 18 actions are unchanged.
- `rationale`: written anew and shorter. The finding is only about the actions besides the four kinds, which have findings and exceptions of their own. Examples are `ReplicateObject` and `AbortMultipartUpload`, each with its precondition. `BypassGovernanceRetention`, `ListBucketMultipartUploads` and `UpdateObjectEncryption` are not named.
- `remediation`: first find everyone who relies on the statement for any of its actions. Then give each action that is still needed, and not meant for everyone, a statement with a named principal. Only then reduce the public statement to what is public on purpose, or remove it. `RestrictPublicBuckets` would also stop wanted public readers.
- `description`, `dashboard_name`, `references` and all given fields are unchanged. The title is still true: such a policy has actions besides the four kinds.
- Form as in the given file: four spaces, CRLF, one line end at the end.

## Outcomes, reasoned with RULE-FORMAT.md (no engine was run)

| Statement for everyone, `Allow` | An action of the list | Every action | Reported |
|---|---|---|---|
| `s3:GetObject`, `s3:ReplicateObject`, `s3:BypassGovernanceRetention` | yes | no | yes |
| `s3:*Object` | yes (`ReplicateObject`, `RestoreObject`) | no | yes |
| `NotAction` with `s3:DeleteBucket` | yes | no, one is named | yes |
| `NotAction` with all 18 | no | no | no |
| `s3:GetObject`, `s3:PutObject` | no | no | no |
| `s3:*`; `*`; `S3:*` with `s3:RestoreObject`; `NotAction` with `iam:*` | yes | yes | no |
| Neither `Action` nor `NotAction` | unknown | unknown | unknown |

## Pages read (docs.aws.amazon.com)

In the references:

- `service-authorization/latest/reference/list_amazons3.html`: in parts. For the first two thirds I had only answers to my questions about it, then a short preview, then the text of the last part.
- `AmazonS3/latest/userguide/using-with-s3-policy-actions.html`: the object operations and all after them.
- `AmazonS3/latest/userguide/access-control-block-public-access.html`
- `AmazonS3/latest/userguide/replication-requirements.html`
- `AmazonS3/latest/API/API_AbortMultipartUpload.html`

Not in the references: `userguide/object-lock.html`, `userguide/object-lock-managing.html`, `userguide/mpuoverview.html`, `userguide/add-bucket-policy.html`, `API/API_ListMultipartUploads.html`.

## Open questions

1. The names **Permissions** and **Bucket policy** were in the given text. I found them in `add-bucket-policy.html`, which is not in the references.
2. The rationale says that the four kinds "have findings and exceptions of their own". In a ruleset with one of those rules turned off, that kind has no finding.
3. Several patterns that cover every action only together, such as `s3:A*` to `s3:Z*`, are reported by this rule. This follows from `containEveryAction` in RULE-FORMAT.md. The requirement does not name the case.
4. That seven actions are not confirmed is taken from the requirement. I did not search all AWS pages again. The text names one of the seven as an example, `TagResource`.

## After the review

- The conditions were accepted and are unchanged, as are all other fields.
- `remediation`: the first version asked only who relies on the other actions, and then allowed removing the whole statement. Someone who only reads could have lost access unnoticed. The check now covers all actions, and the new statement for named principals comes before the change of the public one.
- `rationale`: 616 characters without tags in 3 sentences (161, 212 and 241). `remediation`: 849 in 4 sentences.
- The clause about `ListBucketMultipartUploads` is gone, and with it the question about a sixth reference. `BypassGovernanceRetention` is gone too, because it needs two preconditions. The two examples left need no other permission in the policy.
- No page was opened again for this. The facts left were in the first version and are in the references, except the console names in question 1.

## Separation

Files opened, all in `piarun-rule-writer`: `REQUIREMENTS-SEVERAL-KINDS.md`, `REQUIREMENTS-OTHER-ACTIONS.md`, `WRITING-GUIDE.md`, `RULE-FORMAT.md`, `GLOSSARY.md`, `given/several-kinds/s3-bucket-world-policy-other.json`. Written: the rule file and this file, and small scripts in the temporary folder of the session that build the rule file, compare its texts with the two requirements and change these notes. For the review I opened only my own two files, the given rule and the two requirements again.

Pages opened: those listed above, no others. No web search.

Not opened: any other rule, checkout, Git history, or Scout Suite source. The tool stored some long page answers as files on this computer; I did not open these files and asked for the pages again in parts.

In my context without my doing: the general instructions of the user, the `AGENTS.md`, branch name, list of changed files and last commit titles of another checkout of the project, the owner's decision on ticket 111, and the result of the review as the coordinator sent it. They contain no text or condition of a rule.
