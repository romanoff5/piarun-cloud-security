# Notes for the rule about inline policies that allow everything (X-113)

[Ticket 114](../pci-01r/issues/114-inline-policy-allows-everything.md). Written by the writer on 2026-12-31, from the [requirement](inline-full-privileges-requirement.md).

## Pages read

All on 2026-12-31, each opened once with a fetch tool that returned the page text.

| Page | Fact used |
|---|---|
| `IAM/latest/UserGuide/best-practices.html` | People should use temporary credentials through roles, for example with IAM Identity Center. Last accessed information helps to reduce rights. Service control policies and permissions boundaries set a maximum and grant nothing |
| `IAM/latest/UserGuide/access_policies_managed-vs-inline.html` | An inline policy belongs to exactly one user, group or role. A managed policy stands alone and has an ARN. AWS recommends `AdministratorAccess` only for the account administrator |
| `singlesignon/latest/userguide/permissionsetsconcept.html` | IAM Identity Center creates and controls a role in each assigned account, and updates these roles when the permission set changes. A permission set can hold an inline policy |
| `IAM/latest/UserGuide/access_policies_job-functions.html` | `AdministratorAccess` covers every action, service and resource, and its holder can pass rights on. This supports "control of the account" |
| `IAM/latest/UserGuide/access_policies_manage-attach-detach.html` | An inline policy is stored in the identity. Look at recent activity before a change. Console: `Permissions` tab, `Remove` |

The last two are the pages that the requirement offers as help. No other page was opened.

## Conditions

| Part | From the requirement |
|---|---|
| `Effect` `equal` `Allow` | `Effect` is `Allow` |
| `this` `withKey` `Action` | The statement has an entry `Action` |
| `Action` `containAtLeastOneOf` `*`, `*:*` | One element of it is `*` or `*:*`. A single text counts as a list with one element |
| `Resource` `containAtLeastOneOf` `*` | One element of `Resource` is `*` |
| `this` `allowsEveryRequest` | The condition with the same name, asked of the whole statement |

`withKey` and `containAtLeastOneOf` on `Action` are two different questions: whether the entry is there, and what it holds. Without the first one, a statement with `NotAction` would be unknown and not secure.

A single question would also do: `not` around `Action` `containNoneOf`, because `containNoneOf` is met without a value. I did not use it. It is hard to read, it depends on an exception for missing values, and it makes an `Action` that is `null` secure.

## Outcomes, derived from RULE-FORMAT.md (no engine was run)

| Statement | Outcome | Why |
|---|---|---|
| All five parts met | Insecure | `and` |
| `Effect` is `Deny` | Secure | The first part is not met, whatever the others say |
| `NotAction`, no `Action` | Secure | `withKey` is not met. The part about the elements is unknown, but one part that is not met decides |
| Neither `Action` nor `NotAction` | Secure | The same. The format cannot tell this damaged statement from the one above without one more question, and the requirement does not ask for it |
| `Action` is there and `null` | Unknown, if nothing else makes it secure | `withKey` is met, the elements are unknown |
| `Resource` absent, for example with `NotResource`; the rest met | Unknown | `containAtLeastOneOf` without a value is unknown |
| `Resource` absent and `Action` is `s3:*` | Secure | The part about `Action` is not met |
| `Effect` absent, the rest met | Unknown | `equal` without a value is unknown |
| A condition that limits the requests | Secure | `allowsEveryRequest` is not met |

## Unclear, or not in a source

1. **`AWSReservedSSO_`:** none of the five references names this prefix. The requirement gives it, and the page about permission sets supports only the rest of the sentence. The guide wants every fact in a reference; all five places are taken. The specifier has to decide.
2. **One statement that is not in a list:** IAM permits `Statement` as a single object. The given path ends in `Statement.id`, which would then mean the fields of the object and not the statement. The outcome is right only if the collection makes a list of it. I did not look this up.
3. **No `Condition`:** I read RULE-FORMAT.md so that `allowsEveryRequest` is met when the statement has no `Condition`. It also says that a statement without what the operator asks for is unknown. If this meant a missing `Condition`, the rule would find almost nothing. Please test it.
4. **`allowsEveryRequest` and MFA:** the format does not say whether a condition on `aws:MultiFactorAuthPresent` is a limit.
5. **Other patterns:** `Action` such as `**` or `?*`, a list of all services, and `Resource` such as `arn:aws:*` are secure here, as the requirement says. They can allow as much.
6. **Rights over several statements:** each statement is judged alone. Two that allow everything only together are not found.
7. **Service-linked roles:** AWS lets their inline policies be deleted only in the service that uses the role. The remediation does not say so, to stay within four sentences.
8. **Other statements of the policy:** `Remove` deletes the whole policy, not only the statement that was found. The remediation asks for a replacement by a managed policy first, but does not name this separately.
9. **Title:** I could not check that no other rule has the same one, because I opened no other rule.
10. No source contradicts the requirement. That a list of managed policies does not show the policy follows from where it is stored; no page says it in these words.

## Checks

- A script confirmed: the JSON parses, four spaces, newline at the end, all given fields unchanged, only `<code>` and `<b>`, titles of 60, 61 and 60 characters for `user`, `group` and `role`.
- The same script found no six words in a row that are also in the requirement, the guide, the rule format or the glossary.
- **Not checked by script:** the same comparison with the AWS pages. I did it by reading only.
- The conditions were not run in an engine.

## What I was exposed to

- **In my context without asking:** the instructions of the repository `piarun-cloud-security` (`AGENTS.md`) and the global ones of the user; its branch and Git status, with the names of one changed and two new files, among them ticket 114 and a requirement with a similar name; the titles of five commits, which mention IAM rules of ticket 33. No rule text and no condition was in it.
- **Opened in this folder:** `REQUIREMENTS-114.md`, `WRITING-GUIDE.md`, `RULE-FORMAT.md`, `GLOSSARY.md` and `given/114/iam-inline-policy-allows-full-privileges.json`. Nothing else, and no folder was listed. No file, search or Git command in the repository.
- **From training:** I know Scout Suite as a project, and the given `path`, `key` and `_ARG_0_` look like its way of naming rules for inline and managed policies. I know that it has rules about IAM policies that allow too much. I did not recall the text of one and used none. I cannot rule out an influence that I do not notice.
- I know the AWS facts about IAM from training too; the texts use those that the pages above support, apart from the prefix in point 1.

## Changes after the check (2026-12-31)

- **New source read:** `singlesignon/latest/userguide/using-service-linked-roles.html`. Fact used: IAM Identity Center may create, change and delete roles with the name prefix `AWSReservedSSO_`. This supports the prefix in the remediation and closes point 1 above. That such a role is changed in the permission set still comes from the page about permission sets. There are now six references.
- **Remediation:** the third sentence now says that the whole policy is deleted, and that rights of its other statements that are still needed have to move to the managed policy first. This closes point 8. It still has four sentences.
- **Answered by the requirement:** points 2, 3 and 4 (a single statement becomes a list; no `Condition` allows every request; a condition on MFA is no limit). Point 5 and 6 stay out on purpose. Points 7 and 9 are unchanged.
- **Conditions and title** are unchanged. The coordinator reports that the outcomes are right in the engine; I did not run it.
- **Checks repeated** with the same script, also against the new section of the requirement. The comparison with the new AWS page was done by reading only.
- **Exposure:** besides the new page, only `REQUIREMENTS-114.md` and my own two files were opened.
