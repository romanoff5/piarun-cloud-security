# IAM and KMS: what is left to write

Requirement for [ticket 25](../pci-01r/issues/25-aws-collectors-iam-kms.md), written on 2026-12-26. Its author has read the inherited files; whoever writes the code has not.
The [requirement of the base](base-requirement.md) names the files that stay closed, and its rules hold here too. The [conditions for every ticket](../pci-01r/spec.md#conditions-for-every-ticket) hold as well.

**Also closed, with their history:** `ScoutSuite/providers/aws/facade/iam.py` and `kms.py`, everything in `ScoutSuite/providers/aws/resources/iam/` and `ScoutSuite/providers/aws/resources/kms/`, and the same files of other
providers and of upstream.

Own code of the owner is already in the files named here and is **not written again**. Only the parts below are missing. Use the names of `piarun.providers.aws`, `every_page` of
`facade/listings.py`, and `report_failure`. Look at `facade/listing.py` and `resources/macie/base.py` for the style.

## 1. KMS

`tests/contract/test_aws_kms.py` says what it does. `tests/test_p5_kms_grants_completeness.py` and `tests/test_m06_kms_rotation.py` hold the names of methods; their paths change later.

| File | There | Missing |
|---|---|---|
| `facade/kms_grants.py` | Everything | Nothing |
| `facade/kms.py` | `_policy_facts` | The class `KMSFacade(KMSGrantsFacade)` |
| `resources/kms/key_facts.py` | Everything | Nothing |
| `resources/kms/grants.py` | `account_of`, `Grants.fetch_all` | The constructor and `_parse_grant` |
| `resources/kms/keys.py` | – | `Keys` |
| `resources/kms/base.py` | – | `KMS`, a `Regions` for `kms` with the child `(Keys, 'keys')` |

**`KMSFacade`**

- `async get_keys(region)`: every key of `ListKeys` as AWS returns it (`KeyId`, `KeyArn`), and in the same mapping three details, one request each for a key, read side by side:
  - `GetKeyPolicy` with the policy name `default`: what `_policy_facts` makes of `Policy`. If it fails, `policy_collection_status` is `failed` and `policy` is not set.
  - `DescribeKey`: the whole answer as `metadata`. Not set if it fails.
  - every page of `ListAliases` for this key: the list as `aliases`. Not set if it fails.
- A detail that fails leaves a message with `report_failure` and nothing else. The run makes the gap from it. The key stays.
- If the list itself fails with an error that the base raises: the gap of `ListKeys` with the Region, a message, and an empty `IncompleteList`.
- `async get_key_rotation_status(region, key_id)`: the answer of `GetKeyRotationStatus`, or `None` and a message.

**`Grants(facade, region, key_id)`** has the attributes `region` and `key_id`. `_parse_grant(raw_grant)` returns the grant ID and a mapping:

| Name | From |
|---|---|
| `key_id`, `grant_id`, `name`, `create_date` | `KeyId`, `GrantId`, `Name`, `CreationDate` |
| `grantee_principal`, `retiring_principal`, `issuing_account` | `GranteePrincipal`, `RetiringPrincipal`, `IssuingAccount`, unchanged |
| `operations`, `constraints` | `Operations`, `Constraints` |
| `arn` | `format_arn` with the partition of the facade, `kms`, the Region, the account from `account_of` and `grant/ID`; `None` without an account |

**`Keys(facade, region)`** is an `AWSCompositeResources` with the child `(Grants, 'grants')`.

- `_parse_key(raw_key)`, async: the key ID, and `described(raw_key)` after `add_rotation(key, self.facade.kms, self.region)`, plus `aliases`: one mapping for each alias that has `AliasArn` and `AliasName`, with `id`
  (`get_non_provider_id` of the ARN), `name` (without the leading `alias/`), `arn` and `key_id` (`TargetKeyId`).
- `fetch_all()`: every key under its ID, then the grants of each key, then `grants_collection_status` of each key: the entry `(Region, key ID)` of `facade.kms.grants_collection_status`, or `unknown` if the
  facade has no such mapping or entry.

## 2. IAM

`tests/contract/test_aws_iam.py`, `test_aws_iam_report.py` and `test_aws_iam_permissions.py` say what it does; `iam_collection.py` collects for them. Every one of these tests passed with the inherited collector.

| File in `piarun/providers/aws/` | There | Missing |
|---|---|---|
| `facade/iam_account.py`, `facade/iam_principals.py` | Everything | Nothing |
| `facade/iam_inline.py` | `_policy_names`, `_document` | The class `IAMInlineFacade(IAMPrincipalsFacade)` |
| `facade/iam_report.py` | – | The class `IAMReportFacade(IAMPrincipalsFacade)`: credential report and MFA devices |
| `facade/iam.py` | – | The class `IAMFacade` with the classes above, and the lists |
| `resources/iam/relationships.py` | Everything | Nothing |
| `resources/iam/users.py` | `_key_review` | `Users` |
| `resources/iam/groups.py`, `roles.py`, `policies.py`, `passwordpolicy.py`, `credentialreports.py` | – | `Groups`, `Roles`, `Policies`, `PasswordPolicy`, `CredentialReports` |
| `resources/iam/permissions.py` | – | The tree of permissions |
| `resources/iam/base.py` | – | `IAM` |

IAM has no Region. Every failure below leaves the gap of its operation (`record_listing_failure('iam', error, operation)`) and a message (`report_failure`), unless it says otherwise. No detail that fails stops another one.
Methods with a name in quotation marks are called by tests, so the names stay. Other files in these folders are own code: use them and leave them.

### Inline policies, `IAMInlineFacade`

`_get_and_set_inline_policies(resource, iam_resource_type)` for `user`, `group` and `role`: reads every name, then every document one after the other, and sets on the resource

- `inline_policy_collection_status`: `unknown`, or `complete` after everything was read;
- `inline_policies`: `{get_non_provider_id(name): {'PolicyDocument': normalize_policy_statements(document), 'name': name}}`. Documents that were read before a failure stay;
- `inline_policies_count`, only if complete.

A failure leaves the gap `IAMInlinePolicyInventory` and **no** message. If there is no client, only the first two are set. Write the names of the operations out (`list_user_policies`), so that the tool for the permissions finds them.

### Credential report and MFA, `IAMReportFacade`

- `get_credential_reports()`: asks for a report with `GenerateCredentialReport` until its state is `COMPLETE`, at most three times with 0.1 seconds between (`asyncio.sleep`), then reads `GetCredentialReport`. The content is CSV in UTF-8 with
  names in the first line. Returns one mapping for each further line.
  - Never complete: a message, no gap, `[]`. A failure of either operation: the gap `GetCredentialReport`, a message and an empty `IncompleteList`.
  - The code `ReportNotPresent`: no gap and no message, only a warning in the log `scout`; an empty `IncompleteList`. Since 2026-12-31 it is a gap like every other failure ([X-48](../../docs/pci/PCI-02/DISAGREEMENTS.md), ticket 33).
- `get_user_mfa_devices(username)`: every page of `ListMFADevices`, or `None` after a failure.
- `get_virtual_mfa_devices()`: every page of `ListVirtualMFADevices`, or `None` if it is not complete. Pages come from `get_all_pages` of the base, which records some failures itself.

### Lists, `IAMFacade`

All lists come from `get_all_pages('iam', None, …)`. The details of all entries are read side by side with `get_and_set_concurrently`.

| Method | List | Details of each entry |
|---|---|---|
| `get_users()` | `ListUsers` | inline policies, `_get_and_set_p4b2_user_groups`, `_get_and_set_p4b2_user_details`, managed attachments (`user`), tags, login profile, access keys, MFA devices |
| `get_groups()` | `ListGroups` | users, inline policies, managed attachments (`group`) |
| `get_roles()` | `ListRoles` | inline policies, instance profiles, tags, `_get_and_set_p4b_role_details`, `_get_and_set_p4b_attached_policies` |
| `get_policies()` | `ListPolicies` with `OnlyAttached=True` | the document, then what it is attached to |

- Tags of users and roles: `tags` is `{'Tags': every page of ListUserTags or ListRoleTags, 'IsTruncated': False}`. A failure is **not** caught here; the base makes the gap from it, and `tags` is not set. This changes in a later step.
- "_get_and_set_user_login_profile": `LoginProfile`, and `login_profile_collection_status` `complete` or `failed`. The code `NoSuchEntity` says that the user has no password: `complete`, without `LoginProfile`, gap and message.
- "_get_and_set_user_access_keys": every page of `ListAccessKeys` as `AccessKeys`; not set after a failure.
- "_get_and_set_user_mfa_devices": `MFADevices` is the result of `get_user_mfa_devices`.
- "_get_and_set_group_users": `Users` is the `UserId` of every user on every page of `GetGroup`; not set after a failure.
- Roles: `assume_role_policy` is `{'PolicyDocument': normalize_policy_statements(document)}` in place of `AssumeRolePolicyDocument`, and `instances_count` is `'N/A'` (EC2 sets it later), both before any detail is read.
- Instance profiles of a role (`ListInstanceProfilesForRole`): `instance_profiles` is `{InstanceProfileId: {'arn': …, 'name': InstanceProfileName}}`, and `instance_profiles_inventory_status` `complete`, or `failed` if the list failed or is
  incomplete. The names that were read stay.
- Policy: `GetPolicyVersion` with the ARN and `DefaultVersionId`; `PolicyDocument` is the normalized document. If it fails: only a message, and nothing else is read or set. Then `attached_to` is `None` (unknown) until
  `ListEntitiesForPolicy` was read completely with `get_multiple_entities_from_all_pages`; then `{'groups' | 'roles' | 'users': [{'name', 'id'}]}` from `PolicyGroups`, `PolicyRoles` and `PolicyUsers`, without empty lists.
- `get_password_policy()`: the policy; `None` if the code is `NoSuchEntity`; `{'collection_status': 'failed'}` after another failure (`GetAccountPasswordPolicy`).

### Resources

Every class reads its list from `facade.iam` and keeps each entry under its AWS ID. "_parse_user", "_parse_group", "_parse_role" and "_parse_policy" take the raw entry and return the ID and the resource.

- **User:** all fields of AWS and of the facade, with `id`, `name` and `arn` in place of `UserId`, `UserName` and `Arn`, `persistent_key_review_status` from `_key_review(AccessKeys)`, and `Tags` if there are any (`tags` stays too).
  The first of two users with one ID counts.
- **Group:** all fields, with `id`, `name`, `arn` and `users` in place of `GroupId`, `GroupName`, `Arn` and `Users`. `users` is `None` if it is unknown.
- **Role:** only these fields: `id`, `name`, `arn`, `description`, `path`, `create_date`, `max_session_duration` from the AWS fields of these names; `instance_profiles`, `instance_profiles_inventory_status`, `instances_count`,
  `inline_policies`, `inline_policies_count`, `inline_policy_collection_status`, `assume_role_policy`, `permissions_boundary`, `attached_managed_policy_arns` as they are, `None` if they are missing;
  `role_boundary_collection_status` and `attached_managed_policy_collection_status`, `unknown` if they are missing; `service_trust_scope_status` from `review_trust(assume_role_policy, arn)` of `trust_review.py`; `Tags` if there are any.
- **Policy:** `id`, `name`, `arn`, `PolicyDocument`, `attached_to`, and `management`: `AWS` if the ARN begins with `arn:PARTITION:iam::aws:`, otherwise `Customer`.
- An entry without tags or without a document is an error of the class today, and the whole list is missing in the report (X-45). Keep that for now: do not add a default.
- **PasswordPolicy** is the policy itself and not a list. `collection_status` is `success`, `absent` or `failed`. Absent: the values in the test, which are the defaults of AWS; the length is a text there. Otherwise: `PasswordReusePrevention` becomes a truth
  value, and its number goes to `PreviousPasswordPrevented`; `ExpirePasswords` is true if there is a `MaxPasswordAge`.
- **CredentialReports**, "_parse_credential_reports(row)", async, returns ID and resource: all columns; `id` is `get_non_provider_id(user)`, `name` is `user`, `partition` that of the facade. The six dates `password_last_used`, `password_last_changed`,
  `access_key_N_last_used_date`, `access_key_N_last_rotated` are `None` for `N/A` and `no_information`. `last_used` is the newest of the three last uses, or `None`; dates are compared as texts. `mfa_active_hardware`:
  - `False` without MFA (`mfa_active` is not `true`), and then nobody is asked;
  - a user: `None` if the devices are unknown; true if there is at least one and no serial number begins with `arn:`, which only virtual devices have;
  - `<root_account>`: AWS does not list its devices. `None` if the virtual devices are unknown; `False` if an enabled one (with `EnableDate`) belongs to an ARN that ends with `:root`; otherwise true.
  - A malformed answer: a message and `None`.

### `IAM`

An `AWSCompositeResources` with the children `credential_reports`, `groups`, `policies`, `users`, `roles`, `password_policy`, in this order, and the attribute `service = 'iam'`.

- `fetch_all(partition_name='aws', **kwargs)`: the children; `security_contacts` is `{'security': await security_contact(self.facade.iam, partition_name)}`; `password_policy_count` is 0, because the policy is no resource to count.
- `finalize()`, called once after all services were read: joins policies and identities, makes `permissions`, then `add_candidates(self)` and `await add_paths(self, self.facade.iam, partition of the facade or 'aws')`. A failure of the first part leaves
  a message and does not stop the rest. Tests call `finalize()` with a facade that has no methods.
- **Joining:** each identity in `attached_to` gets as `id` the ID of the resource with this name, or `None` if it was not listed. A resource that was found gets the policy's ID in `policies` and the number of them in `policies_counts`.
- **Permissions:** for the inline policies of groups, users and roles, and for managed policies and the identities that were found:
  `permissions[Action | NotAction][action][groups | users | roles][Effect][identity ID][Resource | NotResource][resource][inline_policies | policies][policy ID] = {'condition': Condition or None}`.
  If one policy names the same action and resource twice, the first condition stays.
- A document gets lists for `Statement`, `Action` or `NotAction`, and `Resource` or `NotResource`, in the report too, also for a policy without a known identity. Such a policy makes only an empty branch `Action` or `NotAction`.
- A malformed document leaves a message and stops neither the other policies nor the other steps.

## 3. Repairs of IAM, one after the other

### X-45: one refused detail costs nothing else (E-54)

`tests/contract/test_aws_iam_refused_details.py`.

- **Tags** of a user or role are a detail like the others: after a failure the gap `ListUserTags` or `ListRoleTags` and a message, `tags` is not set, and `tags_collection_status` is `failed`; otherwise `complete`. The resource has
  `tags_collection_status` and stays, without `Tags`.
- **The document of a policy:** after a failure the gap `GetPolicyVersion` and a message, and `PolicyDocument` is `None`. What it is attached to is read all the same. The policy stays.
  It is joined with its identities, but gives no permission: what it allows is unknown. That is no message of its own, because the gap is there.
- **A role without a trust policy** in the answer of `ListRoles`: `{'PolicyDocument': None}`, and the gap `partial`, `iam`, `RoleTrustPolicyMissing` (`record_gap`).
- `review_trust` and the relationships must take `None` for a document without an error. They are own code; report it if they do not.
- Rules that need a document must say for this policy that they lack data. That comes from the rules and not from this code; if a test about it fails, report it and change no rule.

### X-04: policies that are attached to nothing (decision B of PCI-05, E-50)

`tests/contract/test_aws_iam_attachments.py`.

- `ListPolicies` is asked twice, each to its last page: `Scope='Local'` for every policy of the customer, and `Scope='AWS'` with `OnlyAttached=True`. The more than thousand policies of AWS that nobody uses are not asked for. If one of the two lists
  fails, the other stays.
- The resource gets two numbers of AWS: `attachment_count` (`AttachmentCount`) and `permissions_boundary_usage_count` (`PermissionsBoundaryUsageCount`), `None` if AWS did not say.
- Documents and identities are read for every policy as before.
- **A boundary grants nothing.** `ListEntitiesForPolicy` also returns identities that use the policy only as a permissions boundary. If `attachment_count` is 0, `attached_to` shows them, because the policy is in use, but they get neither the policy in
  `policies` nor a permission. Without a number of AWS, the policy counts as attached. The mixed case (attached to one identity and boundary of another) does not change (X-47).
