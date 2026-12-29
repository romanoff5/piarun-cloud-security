# Notes for the ten sample rules

Written 2026-12-29. All pages are on `docs.aws.amazon.com` and were read on that day in the built-in browser.

## Most important questions

1. **Rule 7, exact pattern.** The remediation sends the reader to the pattern of control CloudWatch.1. The requirement does not say which version of the benchmark text the collector compares, or whether spaces and quotes count. If it is another text, a reader who follows the remediation stays flagged. Please compare the two.
2. **Rule 8, same rule ID.** `key` in `given/` has only `_ARG_0_`. If the ruleset has DNS for TCP and for UDP, both with the name `DNS`, they get the same ID. The new title has protocol and port, so the titles differ.
3. **Rule 8, name of a path part.** The condition reads the direction, the protocol and the ports as the name at a path that ends in `id`. RULE-FORMAT.md says this only indirectly (a `.` at the end is "the object itself"). Please confirm it.
4. **Rule 5, password.** The requirement says that the password can be read on the way. The AWS pages that I read do not say this, so the text speaks of queries and results. If you have a source, the password can be added.

## Rules

### 1. sqs-queue-server-side-encryption-disabled
- `sqs-server-side-encryption`: SSE covers the message body and not the metadata; two kinds of keys; anonymous send and receive requests are refused when SSE is on.
- `sqs-key-management`: producers need KMS permissions. It supports the given remediation.
- An empty text in `kms_master_key_id` would count as a key, because `null` asks only for absence. The requirement names only "text, or no value".

### 2. ses-identity-dkim-not-enabled
- `send-email-authentication-dkim`: ways to sign, one of them by the sender itself; an address inherits the setting of its domain.
- `send-email-authentication-dkim-easy`: records in DNS, key of 2048 bits (given remediation).
- `send-email-authentication-dmarc`: what SPF and DMARC check.
- A sender can add its own signature while `DkimEnabled` is `false`. So the title says "Automatic", and the rationale names this limit, which the requirement does not have.
- DMARC is no check of its own: it needs SPF or DKIM to pass. The text says only that receivers can use both.
- The given remediation speaks of a domain. An address cannot turn signing on if its domain has it off.

### 3. s3-bucket-no-versioning
- `Versioning`: three states; versioning can be suspended but not removed.
- `AddingObjectstoVersionSuspendedBuckets`: new objects get the version `null`, the next one replaces it, older versions stay.
- `DeletingObjects`: a delete in an unversioned bucket is permanent.
- `false` includes "suspended", so the title says "Active" and the rationale says that older versions can exist.

### 4. rds-snapshot-public
- `USER_ShareSnapshot`: attribute `restore`, value `all`, encrypted snapshots cannot be public.
- `USER_ShareSnapshot.Public`: every account may copy and restore.
- `share-snapshot-stop`: remove `all` to make it private. For the given remediation.
- "Unknown: one of the fields has no value" is not met in two cases: no name but only account numbers, and another attribute without values. Both are secure, because the other field already decides. The requirement of rule 5 says this openly, the one of rule 4 does not.

### 5. redshift-parameter-group-ssl-not-required
- `connecting-ssl-support`: `require_SSL`, result for each mode of the client.
- `working-with-parameter-groups`: default groups cannot be changed; a restart can be needed; `require_ssl` is `true` by default since 10 January 2025.
- `db-auditing`: the connection log has the field `sslversion`. For the given remediation.
- AWS writes SSL. The text says TLS, as the given remediation does, and explains the name once.

### 6. cloudtrail-no-log-file-validation
- `cloudtrail-log-file-validation-intro`: what validation shows, digest file every hour in the same bucket and in another folder, turning it on validates nothing.
- `cloudtrail-log-file-validation-enabling`: name of the option and of the API parameter.
- `cloudtrail-log-file-validation-digest-file-structure`: no digest files for the time in which validation was off.
- `scout_link` is asked first. Without that, an entry with only a link would be unknown.
- The name `scout_link` itself comes from the inherited product. It is a field and not a text, but the owner may want to know that it is in a new condition and in `given/`.

### 7. logs-no-alarm-root-usage
- `cloudwatch-controls`, CloudWatch.1: root has unrestricted access; the check wants the exact filter; pattern and alarm.
- `cloudwatch-alarms-for-cloudtrail`: where to create a filter and an alarm.
- `MonitoringLogData`: a filter counts only events after its creation.
- The pattern is not in the text, because the guide allows no text of a benchmark.
- The answer is per Region. A Region with unrelated filters is flagged even if the filter for the root user is in another Region. The remediation says so and offers an exception.
- `dashboard_name` in `given/` is "Alarms", but the items are metric filters. The file name also speaks of an alarm.
- The text fits `W-WATCH`. With the level "danger" of today it does not fit the guide, because it needs a second fault.

### 8. ec2-security-group-opens-known-port-to-all
- `security-group-rules-reference`: usual ports for SSH, RDP, MySQL, MS SQL, PostgreSQL, Oracle, DNS and NFS. **MongoDB and SMTP are not on this page**, so their ports have no source here.
- `changing-security-group`: "Edit inbound rules"; the type of a source cannot be changed in an existing rule.
- `security-group-connection-tracking`: open connections that are not tracked end at once; network ACL.
- A flagged network can be a part, such as half of IPv4, because the shared condition looks at a permission as a whole. The rationale says so.
- Protocol `ALL` is not flagged, as the requirement says. I assume that another rule reports it.

### 9. iam-user-without-mfa
- `best-practices`: MFA for IAM users, Identity Center and other identity providers, removal of unused credentials.
- `id_credentials_mfa_enable_virtual`: "Assign MFA device", the device has to be at hand, more than one device.
- `id_credentials_passwords_admin-change-user`: "Manage console access"; access keys go on working.
- Also read, not in the references: `id_credentials_mfa`.
- If the login profile could not be read, `LoginProfile` is missing too, and the condition alone says secure. I rely on `login_profile_collection_status` in `given/` for this case.

### 10. iam-inline-policy-allows-NotActions
- `reference_policies_elements_notaction`: everything that is not listed is allowed, as far as it applies to the resource.
- `reference_policies_evaluation-logic_AccessPolicyLanguage_Interplay`: a Deny wins over an Allow. For the given remediation.
- "Actions that AWS adds later" is not said on the page in these words. It follows from "everything that is not listed", and it is in the requirement and in the given remediation.
- `Effect` without a value is unknown only if there is a `NotAction`. With `Action` the statement is secure, as the requirement says.

## The guide

- A title should be "a phrase and not a sentence", but its example `Queue Policy Lets Everyone Call _ARG_0_` is a sentence. I wrote phrases.
- The codes for the levels (`W-LAYER`, `D-LEAK` and others) are not explained in this folder. I took their meaning from the names and the table.
- "At most two more pages": rule 7 has two sources, so it has three references in all.
- A "danger" may need no second fault, but rules 5, 8 and 10 have limits that can take the danger away. I name the limit in the last sentence.
- "Existing messages are not encrypted" and similar facts in `given/` were not mine to change. I found no conflict with the pages.

## Checks

- Form, fields, order, length of titles (with arguments) and number of sentences: by a script.
- Conditions: with a small evaluator that I wrote from RULE-FORMAT.md, for insecure, secure and unknown. **Not** with the engine of the product. The shared condition `cidr-is-all.json` is not in this folder, so its answer was only assumed.
- Six words in a row: compared by a script with the AWS pages that I read and with the files of this folder. Sentences on limits that repeated the requirement were written again. No match with the AWS pages is left. Three short matches of six or seven words with REQUIREMENTS.md, all around names, were changed as well.

## Separation

- Read outside of this folder: only the AWS pages. Nothing on `nist.gov` was needed. The shared notes folder of the sessions was **not** opened, because this task allows reading only here. My own check scripts were in a temporary folder.
- The app put the owner's general working instructions into my context by itself. They have nothing about rules.
- **Scout Suite from training:** I recognise the ten file names, the path style and the macros as those of Scout Suite. I have a vague memory of some short titles and of the form of some conditions, mainly for security groups and `NotAction`. I did not look them up and did not use them. Where I thought a title could be close, I chose another one.
- The conditions of rules 2, 3 and 7 ask one field for `false`. The requirement leaves no other form, so they can be equal to inherited ones.
- I cannot prove independence from memory. Somebody who may read the old rules should compare the texts.

## Second version, 2026-12-29: conditions of rules 6, 9 and 10

This section replaces what is said above about the conditions of these three rules, and about `scout_link` in the condition of rule 6. The requirement now says what a missing entry and an entry without a value (`null`) mean.

| Rule | Change | Effect |
|---|---|---|
| 6 | `withKey` for `LogFileValidationEnabled` instead of the question about `scout_link` | No field: secure. `null`: unknown. A link together with `false`: insecure |
| 9 | `withKey` for `LoginProfile` instead of `notNull` | `LoginProfile` with `null` and no device: insecure |
| 10 | `withKey` for `NotAction` instead of `notNull` | `NotAction` with `null` and `Allow`: insecure |

- Only `conditions` changed. The titles and the rationales still fit, so I left them.
- Checked again with a small evaluator written from RULE-FORMAT.md, not with the engine of the product: 33 cases, with value, `null` and missing entry, and for rule 6 the link together with the field.
- Read for this: only the changed files of this folder. No web page was needed.
- **Rule 6, evidence:** `given/` applies the evidence only if `scout_link` is absent. An entry with a link and `false` is insecure by the condition, but the evidence does not apply to it. RULE-FORMAT.md does not say which outcome the report then shows. Please check this case in the engine.
- **Rule 9:** the title says "With a Console Password". For `LoginProfile` with `null` this is true only because the requirement says that the entry is there only for users with a password.
- **Rule 10:** a missing `Effect` is unknown only together with `NotAction`. With `Action` the statement is secure, because the row "Secure" says so without a limit.
- **Separation, rule 10:** `withKey` is the form that I vaguely remember for this rule from Scout Suite. My first version had another form. The new one follows from the requirement and from point 7 of the guide, which leave no other operator, but it can now be equal to the inherited condition.
- Answers received: rule 7 (the AWS pattern is not recognised, recorded as a fault of the product), rule 8 (IDs are unique, a path that ends in `id` gives the name), rule 5 (no password in the requirement any more). The texts of these rules stay.
