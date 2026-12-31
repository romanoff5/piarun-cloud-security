# Notes for ticket 33

Written by the writer of the rules, one part for each batch. Its links and names of folders belong to its own folder.

## Batch 1: password policy and root user

Eleven complete rule files: the given fields word for word, and the new ones. Nothing in `given/` was changed.

`given/33/` and the requirement got a batch 4 while I was writing. I wrote none of it, because the task says that batch 4 waits for the owner.

### Open questions

1. **`iam-password-policy-minimum-length`, accounts without a policy.** The scan puts in the length `1`, and AWS asks for eight characters. With an argument of `8` or less, such an account would be reported and the title would be wrong. With `14` it is right.
2. **Rules about characters, accounts without a policy.** The AWS default asks for three of four kinds, but the four rules report all four as not required. Each finding is true on its own, and the rationale names the default. Is this intended?

Neither holds up a file.

### Given texts

No source contradicts one. Incomplete: the remediation of `iam-password-policy-no-expiration` does not say that a maximum age counts at once. Users with an older password must change it at the next sign-in.

### What I found

- **`root-user-tasks.html` has moved.** It leads to `id_root-user.html`, which has the list of tasks and is in `references` instead.
- **Root user and policies.** No policy of IAM limits the root user. Service control policies of AWS Organizations do so in member accounts. The texts therefore say "no IAM policy".
- **Password use.** `password_last_used` also counts sign-ins to other websites of AWS, not only to the console.
- **Signing certificates.** AWS says that some services use them to check signed requests, and gives no list. The page of the credential report explains the column only, so the reference is `API_UploadSigningCertificate`.
- **NIST SP 800-63B-4, section 3.1.1.2,** forbids rules about kinds of characters and a regular change, and asks for a change if there is evidence of a compromise. It asks for 15 characters if the password is the only factor. The text about length does not mention this, because the requirement names no NIST source there.

### Conditions

- The rules with one Boolean ask `this` with `false`. No value is unknown.
- `iam-root-account-used-recently` asks `notNull` before `newerThan`, so that no value is secure. A text such as `no_information` or `N/A` is unknown, as the table says for a text that is no date. AWS writes these two texts into its report, so the scan has to turn them into no value.
- Certificates and keys: one `true` is enough, also if the other one has no value.

## Batch 2: users, groups, roles and keys

Eleven complete rule files. `iam-no-support-role` got a title and `references`, everything else there is given.

### Open questions

1. **`iam-user-unused-access-key-initial-setup`, `N/A`.** AWS writes `N/A` if it knows of no use. The rule needs no value there. If the scan keeps the text, no key would ever be reported. Does it turn `N/A` into no value?
2. **The same rule, a status without a value.** The table says unknown if no key is insecure and a status has no value. If AWS knows a use of this key, the condition says secure, because the key is not insecure with any status. If you want unknown there too, the condition needs one more question.
3. **The same rule, root user.** The row of the root user is an item too. Title and texts are true for it. The given `dashboard_name` is "Users".

None of these holds up a file.

### Given texts

No source contradicts one. The remediation of `iam-group-with-no-users` says to detach the policies first; the console does this by itself, only the API does not.

### What I found

- **`security-support-access.html` does not exist any more.** The address leads to the start of the guide. The page about access to AWS Support is `accessing-support.html`, which is in `references`.
- **`iam-ec2-role-without-instances`.** The given condition compares `Principal.Service` with one text, so a role with a list of services is secure. The new batch 4 has a repair for this.
- **`kms-cmk-rotation-disabled`.** A rotation on demand is possible with automatic rotation turned off, and the condition does not show it. The rationale says so. AWS charges for the first and second rotation only. The period can be 90 to 2560 days. A replica of a multi-Region key takes the setting from the primary key.
- **`iam-role-with-inline-policies`.** That many services and tools create such roles comes from the requirement; I found no page of AWS that says it.
- **Credential report.** It has the first two access keys of a user only. AWS allows two.

### Conditions

- "Has policies" is `withKey` for the entry and `notEmpty` for its content. An absent entry is secure, `null` is insecure.
- `iam-user-no-key-rotation`: if the status or the date makes the key secure, the other one can be missing.
- `iam-group-with-no-users`: `empty` is also met by a list that holds only `null`.

## Batch 3: policies

Five complete rule files.

### Open questions

1. **`iam-assume-role-no-mfa`, spelling.** The condition finds `aws:MultiFactorAuthPresent` and `Bool` in exactly this spelling, as the table says. A policy with another spelling of the key is reported as one without MFA. Can this happen?
2. **`iam-assume-role-no-mfa`, a list as the value.** `["true"]` instead of `"true"` gives unknown, because `true` does not look into lists. Is that what you want?
3. **Service-linked roles in other partitions.** The exception has the text `arn:aws:iam::aws:policy/aws-service-role`. In AWS GovCloud and China, the ARN begins differently, so these policies are judged there. The new batch 4 changes this; I used the text of batch 3.
4. **Arguments that nobody uses.** `iam-inline-policy-allows-non-sts-action` uses argument 0 only, and `iam-managed-policy-allows-non-sts-action` none, although `arg_names` lists "Service" and "Action".

None of these holds up a file.

### Corrections

- `iam-managed-policy-no-attachments` has a new title: "Managed Policy That Currently Gives Rights to Nobody". The former one was too close. Everything else in the file is as before. The new title is also true for a policy that is only used as a permissions boundary, because a boundary gives no rights.

### Given texts

No source contradicts one. Incomplete: the remediation of `iam-managed-policy-allows-NotActions` says to replace `NotAction`. This is not possible in a policy of AWS, which nobody else can edit. The rationale says that such a policy can only be replaced.

### What I found

- **`BoolIfExists`.** AWS confirms the requirement: with `Allow`, it lets requests with long-term access keys pass, because they do not have the key. The option for MFA in the visual editor of IAM writes exactly this form, so such policies are common.
- **Who is locked out by `Bool`.** Sessions of roles and people from an identity provider never have the key. The remediation warns of this.
- **Spelling of actions.** For AWS, `STS:assumerole` is the same as `sts:AssumeRole`. The table reports another spelling all the same. The titles therefore say "Other Than Plain sts:AssumeRole", which is true for it.

### Conditions

- `arn` is asked with `notContainString`, which is met without a value, as the requirement wants.
- "No entry `Action`" is `withoutKey`. `Action` with `null` is unknown, and so is an absent `Effect`.
- MFA: four questions in an `or`, one for each entry that can be absent, and one for `false`. `null` at any of these places is unknown.

### Checks for batches 1, 2 and 3

- **Conditions.** An evaluator that I wrote from RULE-FORMAT.md, with the real paths. 4235 outcomes for 27 rules, also with the given conditions, no difference from the tables, apart from the reading in question 2 of `NOTES-2.md`. They cover every row, absent and `null` entries, `true` and `false` as texts and Booleans, texts that are no date, and all arguments. `containAction` is simple in it: wildcards and any case, but no table of actions. **Nothing ran in the engine of the product.**
- **Titles.** All 27 are different, and none is used elsewhere in `out/` or `given/`. The longest has 73 characters with its argument.
- **Given fields.** Compared by a program: all are unchanged.
- **Equal words.** I compared the texts with the 78 pages of AWS that I had loaded and with NIST SP 800-63B-4. The few short phrases that matched were reworded. No six words in a row are in the requirement for this ticket. The four rules about characters share their text on purpose, and names of places in the console repeat.
- **References.** Every address leads to the page itself, and no rule has more than two beyond those of the requirement.

### Pages read for batches 1, 2 and 3

On 2026-12-31: all pages in `references`; in the IAM guide also `access_policies`, `access_policies_last-accessed`, `id_groups`, `id_roles`, `id_roles_use_switch-role-ec2_instance-profiles`, `id_root-user_manage_add-key`, `reference_policies_elements_action`, `reference_policies_elements_condition_operators` and `id_users_remove`; `API_UpdateAccountPasswordPolicy`; `orgs_manage_policies_scps`; `set-up-ami-tools`.

### What I remember of the old rules

I recognise the names of the files, the macros and the style of the paths as those of Scout Suite. I have a vague memory of short titles about the password policy, inline policies and `NotAction`. I looked nothing up and used none of it.
