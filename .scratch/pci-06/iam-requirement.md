# Requirements for the rules about IAM and KMS

[Ticket 33](../pci-01r/issues/33-rules-iam-kms.md), 2026-12-31. For the writer, with the [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md) and [RULE-FORMAT.md](../../docs/pci/RULE-FORMAT.md). The specifier has read the inherited rules. Nothing here quotes or describes an inherited text.

- `given/33/<file>.json` has the fields that stay, because they are ours or are data. A given remediation, rationale or condition stays word for word, and the new texts have to fit it. Whoever finds that a source contradicts it writes that in the notes.
- Of the 42 files, four are retired and two are [accepted samples](samples.md): `iam-user-without-mfa` and `iam-inline-policy-allows-NotActions`. The other 36 come in four batches: the password policy and the root user; users, groups, roles and keys; policies; and the rules whose answers the owner repaired (E-86).
- Write every one of `description`, `rationale`, `remediation`, `references` and `conditions` that is not given.
- **Unknown** means: nobody can tell, and it is neither secure nor insecure. "No value" is an absent entry and also `null`.
- "Level" is the level that counts after this ticket, so write the text for it.
- The conditions of today and of tomorrow give the same outcome for every item, unless a table names a decision of the owner.
- `GUIDE` stands for `https://docs.aws.amazon.com/IAM/latest/UserGuide/`. Write addresses in full.

## Batch 1: password policy and root user

### Password policy

There is one policy for the IAM users of an account, `iam.password_policy`. In an account without a policy of its own, the scan puts in values: length `1`, and `false` for all others. AWS has a default there that is stricter; read in the source what it asks for. So a text must not say that such an account accepts every password. The policy does not apply to the root user, to access keys, or to people who sign in through IAM Identity Center or another identity provider.

Source for all: `GUIDE` + `id_credentials_passwords_account-policy.html`. For the rules with level "review" also https://pages.nist.gov/800-63-4/sp800-63b.html, section 3.1.1.2.

| File | Item | Insecure | Unknown | Level | What the text has to say, and its limit |
|---|---|---|---|---|---|
| `iam-password-policy-minimum-length` | `iam.password_policy.MinimumPasswordLength`, a number or a text with a number | Lower than argument 0, in our rulesets `14` | No value | **warning**, `W-LAYER`: today danger | Short passwords are found sooner by trying, for example if one is used elsewhere or guessed. MFA still protects. A new minimum counts from the next change of a password, read this in the source |
| `iam-password-policy-reuse-enabled` | `iam.password_policy.PasswordReusePrevention`, a Boolean | `false` | No value | **warning**, `W-LAYER`: today danger | After a change, a user can take the former password again, also one that others know. The rule does not look at how many passwords are remembered |
| `iam-password-policy-no-expiration` | `iam.password_policy.ExpirePasswords`, a Boolean | `false` | No value | **review**, `R-INTENT`: today danger | A password stays valid until somebody changes it. NIST is against a regular change without a reason, while some organizations and benchmarks ask for it: the reader decides which one holds. Remediation given |
| `iam-password-policy-expiration-threshold` | `iam.password_policy`, conditions given | Passwords never expire, or `MaxPasswordAge` is higher than argument 0, in our rulesets `90` | | **review**, `R-INTENT`: today danger | As above. The title has to be true for both cases, and name the argument. Can be reported together with the rule above |
| `iam-password-policy-no-lowercase-required` | `iam.password_policy.RequireLowercaseCharacters`, a Boolean | `false` | No value | **review**, `R-INTENT`: today danger | The policy does not name this kind of character as required. NIST is against such requirements and prefers length; the reader decides |
| `iam-password-policy-no-uppercase-required` | `….RequireUppercaseCharacters` | As above | As above | As above | As above |
| `iam-password-policy-no-number-required` | `….RequireNumbers` | As above | As above | As above | As above |
| `iam-password-policy-no-symbol-required` | `….RequireSymbols` | As above | As above | As above | As above. Read in the source which characters count |

The four rules about characters may share their reason, with the kind of character changed. Their remediations are to be written too: what changes for users who have a password already?

### Root user

The item is a row of the credential report, `iam.credential_reports.id`. The row of the root user has the `name` `<root_account>`. Every other row is secure. AWS makes this report at most every four hours, so it can be that old.

| File | Insecure | Secure | Unknown | Level | What the text has to say, and its limit | Source |
|---|---|---|---|---|---|---|
| `iam-root-account-used-recently` | `password_last_used` is a date of the last 90 days | An older date, or no value: AWS knows of no use | A text that is no date | **warning**, `W-WATCH`: today danger | Nothing limits what the root user can do, so daily work should not need it. A few tasks do need it, and then the finding is expected. Only the password counts here, not the use of an access key | `GUIDE` + `root-user-best-practices.html`, `GUIDE` + `root-user-tasks.html` |
| `iam-root-account-with-active-certs` | `cert_1_active` or `cert_2_active` is `true` | Both are `false` | None is `true`, and one has no value | danger, `D-TAKE` | Whoever has the private key of the certificate can act as the root user in the few services that accept such requests. Read in the source what these certificates are for. Remediation given | `GUIDE` + `id_credentials_getting-report.html` |
| `iam-root-account-with-active-keys` | `access_key_1_active` or `access_key_2_active` is `true` | As above | As above | danger, `D-TAKE` | Whoever has the key controls the account, without MFA for most requests. Policies of the account cannot narrow it. The remediation is to be written too: what has to be looked at before the key is deleted? | `GUIDE` + `root-user-best-practices.html`, `GUIDE` + `id_root-user_manage_delete-key.html` |

`true` and `false` are texts here.

## Batch 2: users, groups, roles and keys

`USER` stands for `iam.users.id`, `REPORT` for `iam.credential_reports.id`. Write the path in full.

### Access keys and passwords

| File | Item | Insecure | Unknown | Level | What the text has to say, and its limit | Source |
|---|---|---|---|---|---|---|
| `iam-user-no-key-rotation` | An access key, `USER.AccessKeys.id` | `Status` equals argument 0, `Active` or `Inactive`, and `CreateDate` is more than argument 1 days ago, in our rulesets `90` | One of the two has no value, or the date is none, and the other one does not make the key secure | **warning**, `W-LEFT`: `Active` was danger until now | The title names both arguments. The longer a key is valid, the longer a copy that somebody else has works. An `Inactive` key gives no access as long as nobody turns it on again; the text has to be true for both. The rule does not know who uses the key. The remediation is to be written too: prefer to replace the key by temporary credentials, otherwise a second key first, and delete the old one last | `GUIDE` + `id_credentials_access-keys.html`, `GUIDE` + `id-credentials-access-keys-update.html` |
| `iam-user-unused-access-key-initial-setup` | A row of the report, `REPORT` | `access_key_1_active` is `true` and `access_key_1_last_used_date` has no value; or the same for `access_key_2_…` | No key is insecure, and a status has no value | warning, `W-LEFT` | An active key for which AWS knows no use. **The name of the file promises more than the rule knows:** nobody can tell when or why the key was made. A key of today is reported too, and one that was last used before AWS began to record it; read the date in the source. The remediation is to be written too | `GUIDE` + `id_credentials_getting-report.html`, `GUIDE` + `best-practices.html` |
| `iam-user-with-multiple-access-keys` | `USER`, conditions and remediation given | Both keys of the user are active | | warning, `W-LEFT` | Two are normal for the days of a change. Afterwards, one of them is a second way in that nobody watches | `GUIDE` + `id_credentials_access-keys.html` |
| `iam-user-with-password-and-key` | `USER`, conditions and remediation given | The user has a console password and at least one access key, active or not | | warning, `W-BROAD` | One identity for a person and for programs: a leak of either gives the rights of both, and the logs do not say as easily who acted. An inactive key counts too | `GUIDE` + `best-practices.html` |

`true` and `false` in the report are texts.

### Policies that belong to one identity

"Has policies" means: the entry is there and not empty. An absent entry is secure. An entry without a value counts as not empty; another check of the product makes the item unknown then.

| File | Item | Field | Level | What the text has to say, and its limit | Source |
|---|---|---|---|---|---|
| `iam-user-with-policies` | `USER` | Argument 1 is the name of the field: `inline_policies` or `policies`. Argument 0 is the kind for people: `inline` or `managed` | **warning**, `W-BROAD`: `managed` was danger until now | The policy is at the user itself and not at a group or role. Rights that somebody gave to one person are easily forgotten when the task of this person changes. The title names argument 0 and has to read well with both. The rule does not look into the policy. The remediation is to be written too | `GUIDE` + `access_policies_managed-vs-inline.html`, `GUIDE` + `best-practices.html` |
| `iam-group-with-inline-policies` | `iam.groups.id` | `inline_policies` | warning, `W-BROAD` | An inline policy exists in this one place only: it has no versions, and nobody finds it in the list of policies. AWS recommends it only for a strict one-to-one relation. Remediation given | `GUIDE` + `access_policies_managed-vs-inline.html` |
| `iam-role-with-inline-policies` | `iam.roles.id` | `inline_policies` | warning, `W-BROAD` | As above. Many services of AWS and many tools create roles with an inline policy | As above |

### Others

| File | Item | Insecure | Unknown | Level | What the text has to say, and its limit | Source |
|---|---|---|---|---|---|---|
| `iam-group-with-no-users` | `iam.groups.id` | `users` is an empty list | No value | warning, `W-LEFT` | Its rights work again for whoever is added to it. Remediation given | `GUIDE` + `best-practices.html` |
| `iam-ec2-role-without-instances` | The principal of a trust statement of a role, conditions and remediation given | Amazon EC2 may assume the role, and no instance that was read uses it | | warning, `W-LEFT` | Whoever may start an instance and pass this role gets its rights. Only running or stopped instances count, not launch templates or Auto Scaling groups without an instance | `GUIDE` + `best-practices.html`, `GUIDE` + `id_roles_use_switch-role-ec2.html` |
| `iam-no-support-role` | `iam.support_access.id`; only the title is missing | No identity has the policy `AWSSupportAccess` | | warning, `W-RECOVER`; "danger" in `cis-1.2.0` | The given rationale says that other policies are not looked at, so the title may not say that nobody can contact AWS Support | https://docs.aws.amazon.com/securityhub/latest/userguide/iam-controls.html#iam-18, https://docs.aws.amazon.com/awssupport/latest/user/security-support-access.html |
| `kms-cmk-rotation-disabled` | A key, `kms.regions.id.keys.id` | `rotation_enabled` is `false`, `origin` is `AWS_KMS`, `key_manager` is `CUSTOMER` and `key_enabled` is `true` | None of the four makes the key secure, and one has no value | warning, `W-LAYER` | All that was ever encrypted with the key hangs on one key material. Rotation makes new material for new data; read in the source what happens to the old one and to data that exists. AWS rotates only symmetric keys whose material it made; the scan leaves others out. Names: "customer managed key", not "CMK". The remediation is to be written too: the period can be chosen, read the limits and the costs | https://docs.aws.amazon.com/kms/latest/developerguide/rotate-keys.html |

## Batch 3: policies

A policy document has a list of statements. `INLINE` stands for `iam._ARG_0_s.id.inline_policies.id.PolicyDocument.Statement.id`, where argument 0 is `user`, `group` or `role`; `MANAGED` for `iam.policies.id.PolicyDocument.Statement.id`; `TRUST` for `iam.roles.id.assume_role_policy.PolicyDocument.Statement.id`. Write the path in full. The item is one statement.

**Not judged in managed policies:** those that AWS made for its service-linked roles. They are secure for each of these rules: `iam.policies.id.arn` contains `arn:aws:iam::aws:policy/aws-service-role`. Policies of AWS that are attached to something are judged like those of the customer, but the customer cannot change them, only replace them. An `arn` without a value counts as one that does not contain it.

| File | Item | Insecure | Unknown | Level | What the text has to say, and its limit | Source |
|---|---|---|---|---|---|---|
| `iam-managed-policy-allows-NotActions` | `MANAGED` | `Effect` is `Allow`, and the statement has an entry `NotAction` | `Effect` has no value, and there is an entry `NotAction` | danger, `D-TAKE` | As the accepted sample for inline policies, in own words. A managed policy can be attached to many identities. `Resource` and `Condition` can narrow it, and the rule does not look at them. Remediation given | `GUIDE` + `reference_policies_elements_notaction.html` |
| `iam-inline-policy-allows-non-sts-action` | `INLINE` | `Effect` is `Allow`, and the statement has no entry `Action`, or one of its actions is another text than `sts:AssumeRole`. Empty texts do not count. A pattern such as `*` or `sts:*` is another text, and so is another spelling | `Effect` or `Action` is there without a value, and the other one does not make it secure | **review**, `R-INTENT`: today danger | For organizations in which identities only switch to roles and have no other rights. Whoever does not work like this ignores the rule; nothing is wrong with the statement as such. For argument 0 `role`, the text has to make sense too. The remediation is to be written too | `GUIDE` + `id_roles_use_permissions-to-switch.html`, `GUIDE` + `best-practices.html` |
| `iam-managed-policy-allows-non-sts-action` | `MANAGED` | As above | As above | **review**, `R-INTENT`: today danger | As above. The arguments in `arg_names` are not used | As above |
| `iam-managed-policy-no-attachments` | `iam.policies.id` | `attached_to` is an empty object | No value | warning, `W-LEFT` | Whoever attaches it later gives old rights that nobody checked. It can be in use as a permissions boundary, which does not count as attached here. Remediation given | `GUIDE` + `access_policies_manage-attach-detach.html`, `GUIDE` + `access_policies_boundaries.html` |
| `iam-assume-role-no-mfa` | `TRUST` | `Effect` is `Allow`, the statement covers `sts:AssumeRole`, `Principal` is an object with an entry `AWS` in any case, and MFA is not asked for | One of these questions cannot be answered, and none makes it secure | **warning**, `W-LAYER`: today danger | See below. Roles that programs of another account assume cannot have MFA; for them, the finding is expected. The remediation is to be written too | `GUIDE` + `id_credentials_mfa_configure-api-require.html` |

**MFA is asked for** only if `Condition` has an entry `Bool`, that has an entry `aws:MultiFactorAuthPresent`, and its value is `true`. If one of these entries is absent, or the value is `false`, MFA is not asked for. `BoolIfExists` does not count: read in the source what it means for requests with long-term access keys. A `Principal` that is the text `*` is secure here, because another rule reports it.

## Batch 4: rules with repaired answers

The owner decided on 2026-12-31 (E-86) that these rules give other answers than before. The tables count, not the answers of today. `given/33/` has their fields, some with changes for the repair. **Conditions of all files of this batch are to be written**, also where a former one was ours.

### `iam-assume-role-policy-allows-all`

| | |
|---|---|
| Item | `TRUST`. For the three rules about trust policies, `Effect`, the action and the principal are asked at the statement |
| Insecure | `Effect` is `Allow`, the statement covers `sts:AssumeRole`, and it `allowsEveryone` |
| Secure | One of the three is not met |
| Unknown | One cannot be answered, and none makes it secure |
| Level | danger, `D-TAKE` |
| Limit | Whoever has any AWS account can assume the role and has its rights. A condition that names callers or their network counts as a limit; an external ID does not, because it is no secret. Remediation given |
| Source | `GUIDE` + `reference_policies_elements_principal.html`, `GUIDE` + `confused-deputy.html` |

### `iam-assume-role-lacks-external-id-and-mfa` (X-112)

| | |
|---|---|
| Item | `TRUST` |
| Insecure | `Effect` is `Allow`; the statement covers `sts:AssumeRole`; `Principal` is an object with an entry `AWS` in any case, and `Principal.AWS` `isCrossAccount` for `_ACCOUNT_ID_`; MFA is not asked for, as in batch 3; and no external ID is asked for |
| An external ID is asked for | `Condition` has `StringEquals` or `StringLike`, with an entry `sts:ExternalId` that is not empty |
| Secure | One of these is not met, for example MFA **or** an external ID is asked for |
| Unknown | One cannot be answered, and none makes it secure |
| **Changed** | `BoolIfExists` with `aws:MultiFactorAuthPresent` does not ask for MFA: requests with long-term access keys pass it |
| Level | danger, `D-TAKE` |
| Limit | An external ID helps if a service of another company assumes the role for many customers; MFA helps for people. If both accounts belong to one owner, perhaps neither is needed. Other conditions, such as one for the organization, are not looked at. Remediation given |
| Source | `GUIDE` + `confused-deputy.html`, `GUIDE` + `reference_policies_condition-keys.html` |

### Policies that give too much

`Condition` of a policy without a principal is asked with the new operator `allowsEveryRequest`, see the rule format. The exception for service-linked roles is **changed** (X-114): `iam.policies.id.arn` contains `:iam::aws:policy/aws-service-role`, in every partition.

| File | Item | Insecure | Level | What the text has to say, and its limit | Source |
|---|---|---|---|---|---|
| `iam-managed-policy-allows-full-privileges` | `MANAGED`, with the exception above | `Effect` is `Allow`, `Action` has the element `*` or `*:*`, `Resource` has the element `*`, and the statement `allowsEveryRequest` | danger, `D-TAKE` | Whoever has the policy controls the account. A few administrators need that; the reader checks who has it. The remediation is to be written too | `GUIDE` + `best-practices.html`, `GUIDE` + `access_policies_job-functions.html` |
| `iam-managed-policy-for-role` | `MANAGED`, with the exception above | `Effect` is `Allow`; the statement covers argument 0 `:` argument 1; it has an entry `NotAction`, or an entry `Action` without the elements `*` and `*:*`; `policy-statement-any-resource.json` is met; and the statement `allowsEveryRequest` | danger, `D-TAKE` | The arguments are `iam` and `PassRole`, or `sts` and `AssumeRole`. The text has to be true for both: whoever has the policy can hand over, or assume, any role that lets them, also a more powerful one. `sts:AssumeRole` also needs a trust policy that lets the caller in. A statement for every action is reported by another rule. Remediation given | `GUIDE` + `id_roles_use_passrole.html`, `GUIDE` + `reference_policies_elements_resource.html` |
| `iam-inline-policy-for-role` | `INLINE`, no exception | As above, with arguments 1 and 2 | danger, `D-TAKE` | As above. Argument 0 is `user`, `group` or `role`. **No other rule reports an inline statement for every action**, so the text does not say that one does | As above |

`policy-statement-any-resource.json` is a shared file, used with `["_INCLUDE_(conditions/policy-statement-any-resource.json)", ["_STATEMENT_"], ["<path of the statement>"]]`. It is met if `Resource` is there and one element is `*` or ends with `/*`.

Unknown for all three: a question cannot be answered, and none makes it secure.

### `iam-lightspin-user-action-denied-for-group` (X-114, X-116)

| | |
|---|---|
| Item | `MANAGED`, without the exception |
| Insecure | `Effect` is `Deny`; `Resource` is there, and one element begins with the ARN of a group in any partition: `arn:aws:iam::111122223333:group/…`, also `arn:aws-us-gov:…` and `arn:aws-cn:…`; the statement has an entry `Action`; and it covers an action on users, see below |
| Actions on users | Every action of IAM for which the [reference](https://docs.aws.amazon.com/service-authorization/latest/reference/list_iam.html) names `user` among the resource types. Ask with `containAtLeastOneAction`, so that patterns and any case count. **`iam:ListGroupsForUser` is an exception:** it counts only if it is written out, in exactly this spelling, because the pattern `iam:*Group*` means actions on groups. `iam:CreateUser`, `iam:SimulatePrincipalPolicy` and `iam:GetContextKeysForPrincipalPolicy` belong to the list in any case |
| Secure | One of these is not met |
| Unknown | One cannot be answered, and none makes it secure |
| Level | danger, `D-TAKE` |
| Limit | An action on a user is checked against the ARN of the user, and not that of a group. So the refusal protects no member of the group, although whoever wrote it probably thinks so. If the same statement also names the users, it can protect them all the same; the rule does not look at that. **The remediation is to be written too** |
| Source | https://docs.aws.amazon.com/service-authorization/latest/reference/list_iam.html, `GUIDE` + `reference_policies_elements_resource.html` |

### `iam-unused-credentials-not-disabled` (X-109, X-110)

| | |
|---|---|
| Item | `REPORT`. Argument 0 is a number of days, `90` or `45` in our rulesets |
| A password is unused | The row is not that of the root user, `password_enabled` is `true`, and `password_last_used` is more than argument 0 days ago; or it has no value, and `password_last_changed` is more than argument 0 days ago |
| A key is unused | `access_key_1_active` is `true`, and `access_key_1_last_used_date` is more than argument 0 days ago; or it has no value, and `access_key_1_last_rotated` is more than argument 0 days ago. The same for `access_key_2_…`. This also holds for the root user |
| Insecure | A password or a key is unused |
| Secure | None is |
| Unknown | None is unused, and one that is enabled has neither date, or a status has no value. For the password of the root user, nothing is ever unknown |
| Root user | The row whose `user` is `<root_account>`. Its `password_enabled` can be `true`, `false` or `not_supported` |
| **Changed** | Credentials that were never used, and the password of the root user |
| Level | **warning**, `W-LEFT`: today danger |
| Limit | Nobody notices if somebody else uses a forgotten credential. The report can be four hours old. AWS knows of no use before a certain day, read it in the source. The remediation is to be written too: turn off first, delete later |
| Source | `GUIDE` + `id_credentials_getting-report.html`, `GUIDE` + `id_credentials_finding-unused.html` |

### Root user and MFA (X-111)

| | `iam-root-account-no-mfa` | `iam-root-account-no-hardware-mfa` |
|---|---|---|
| Item | `REPORT` | The same |
| Insecure | The row of the root user, by its `name`; `partition` is not `aws-us-gov`; the root user has a credential; and `mfa_active` is `false` | The same, but the last question is: `mfa_active` is `false`, or `mfa_active_hardware` is `false` |
| Has a credential | `password_enabled` is something else than the text `false` in any case, also `not_supported` or no value; or one of `access_key_1_active`, `access_key_2_active`, `cert_1_active`, `cert_2_active` is `true` | The same |
| Secure | One of these is not met. **Changed:** a root user without any credential is secure | The same |
| Unknown | The last question cannot be answered, or no credential is `true`, the password is `false` and one of the four keys and certificates has no value; and none makes it secure. `mfa_active_hardware` is a Boolean, or `null` if the devices could not be read | The same |
| Level | danger, `D-TAKE` | danger, `D-TAKE` |
| Limit | The password alone opens an account in which nothing limits the root user. Accounts of an organization can have a root user without credentials. The remediation is to be written too, with more than one device | A virtual device is a program on a phone or computer: whoever copies its secret or controls the device has the second factor. Can be reported together with the other rule. The remediation is to be written too. Read which kinds AWS offers; a security key is hardware too, a passkey that is synchronized is not a device of its own |
| Source | `GUIDE` + `root-user-best-practices.html`, `GUIDE` + `id_root-user.html` | `GUIDE` + `root-user-best-practices.html`, `GUIDE` + `id_credentials_mfa_enable-hw-for-root.html` or the page that replaced it |

### Conditions only

The texts of these three files are those of batches 2 and 3. Write a second version with other conditions to `out/33/repaired/`.

| File | Changed |
|---|---|
| `iam-ec2-role-without-instances` (X-115) | `Principal.Service` is a text or a list. Insecure if one element is `ec2.amazonaws.com` or `ec2.amazonaws.com.cn`, and the other questions of the given conditions hold |
| `iam-managed-policy-allows-NotActions`, `iam-managed-policy-allows-non-sts-action` (X-114) | The exception for service-linked roles, as above |
