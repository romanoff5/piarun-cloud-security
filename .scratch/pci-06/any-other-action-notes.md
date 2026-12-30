# Notes: `s3-bucket-world-policy-other`, any other action

## What changed and why

- `conditions`: the list of 18 actions is gone. `containActionBesides` asks for something of `s3:*` that is none of `s3:Get*`, `s3:List*`, `s3:Put*` and `s3:Delete*`. `Effect`, `allowsEveryone` and `not` `containEveryAction` `s3:*` stay. The last one is still needed, because a statement for every action also has something besides the four kinds.
- `rationale`: 687 characters without tags, three sentences (161, 215, 309). It now says that not every finding means an opening today, with three reasons: actions for other resources, actions not confirmed for outsiders, and names unknown to AWS. It also says why they should go: AWS counts the policy as public, and can add an unknown action later. The example `AbortMultipartUpload` went out to keep the length.
- `references`: `API_AbortMultipartUpload.html` went out, because no text uses it any more. Four pages are left.
- `remediation` (849 characters), `description` (76) and all other fields are unchanged. The remediation already asks to keep only what is public on purpose, with each action named.
- Form as in the given file: field order, four spaces, one element per line, CRLF, one line end at the end.

## Outcomes, reasoned with the new RULE-FORMAT.md (no engine was run)

| Statement for everyone, `Allow` | Besides the four kinds | Every action | Reported |
|---|---|---|---|
| `s3:RestoreObject`; `s3:GetObject` with `s3:RestoreObject`; `s3:*Object` | yes | no | yes |
| `s3:CreateJob`; `s3:CreateBucket`; `s3:RestoreNothing` | yes | no | yes |
| `NotAction` with the four kinds | yes | no, some are named | yes |
| `s3:GetObject`; `s3:GetNothing`; `s3:Get*` | no | no | no |
| `s3:*`; `s3:?*`; `*`; `NotAction` with `iam:*` | yes | yes | no |
| `NotAction` with `s3:*`; `sns:Publish` | no | no | no |
| Neither `Action` nor `NotAction` | unknown | unknown | unknown |

## Where the facts of the rationale are

| Fact | Page in the references |
|---|---|
| Replication from another account, versioning in both buckets | `replication-requirements.html` |
| `CreateAccessPoint` is for access points and does not belong in a bucket policy | `list_amazons3.html`, `using-with-s3-policy-actions.html` |
| A policy for everyone counts as public; an unsupported action too, because it can become supported | `access-control-block-public-access.html` |
| `TagResource` is not confirmed for outsiders | From the earlier requirement. `using-with-s3-policy-actions.html` names it only for Storage Lens groups |

Opened for this task: the first part of `list_amazons3.html`, as answers to a question. The other pages were read earlier in this session and not opened again.

## Open questions

1. Answered by the coordinator: a pattern that fits only actions of the four kinds, such as `s3:G*`, is not reported here. Only a pattern that fits no action of AWS at all counts as a new name. I had read the sentence in RULE-FORMAT.md otherwise; it was unclear and is corrected. I did not open the corrected version.
2. The requirement gives `CreateJob` as an example of an action for something else. The AWS reference names no type of resource for it. The text uses `CreateAccessPoint`, where the page names one.
3. The remediation tells the reader to give a needed action a statement with a named principal. For an action such as `CreateAccessPoint` this does not help: AWS wants it in an IAM identity-based policy. I left the text, because nobody can rely on this statement for such an action.
4. The console names **Permissions** and **Bucket policy** are in `add-bucket-policy.html`, which is not in the references. Nothing changed there.

## Separation

Files opened for this task, all in `piarun-rule-writer`: `REQUIREMENTS-ANY-OTHER-ACTION.md`, `given/any-other-action/RULE-FORMAT.md`, `given/any-other-action/s3-bucket-world-policy-other.json`. A script also read `REQUIREMENTS-SEVERAL-KINDS.md` and `REQUIREMENTS-OTHER-ACTIONS.md` to look for shared phrases. `WRITING-GUIDE.md` and `GLOSSARY.md` were read earlier in this session. Written: the rule file, this file, and a script in the temporary folder of the session.

Pages: only docs.aws.amazon.com, see above. No web search.

Not opened: any other rule, checkout, Git history, or Scout Suite source. In my context without my doing: what the notes in `out/several-kinds` name, and short decisions of the owner that contain no text or condition of a rule.
