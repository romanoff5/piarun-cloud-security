# Ten sample rules

[Ticket 32](../pci-01r/issues/32-rule-list-and-texts.md), 2026-12-29. **Accepted by the owner on 2026-12-29 (E-71)**; the other rules follow their style. A separate session wrote them from the [requirements](samples-requirement.md) and the [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md), without seeing an inherited rule ([its notes](samples/NOTES.md)).
The files are in [`samples/`](samples/) and **not in the product**. "Ours" marks a remediation that was ours already and stays.

## Result of the check

| Check | Result |
|---|---|
| Outcomes, items, evidence and exceptions, compared with the rules of today, with made-up data and all synthetic accounts | The same for all ten files (21 rule IDs), in the second version. The only difference is approved: the numbers of CIS 1.0.0 and 1.1.0 are gone (E-68, decision B) |
| First version | Three rules gave another outcome if an entry has no value or a field is missing. The requirement had not said what this means. It says so now, and the writer wrote these conditions again |
| Copied texts, compared with all rules of the original project | No equal sentence and no six words in a row. Compared with the text of the same rule, no four words in a row either, except the name of a button in the console |
| Conditions | All ten ask the same as the rule of today, and 9 the same as the original project; the writer had neither file, but vaguely remembers the form of some conditions from training (its notes). **This is no proof of independence, and it can hardly be otherwise:** the fields are those of AWS, and the outcomes may not change. Each gets an entry with this reason when it goes into the product |
| Facts | The writer read each on the AWS page that the rule names. The checker has not read them all again |

**Point for the owner:** the remediation of sample 7 is right only after X-86 in the [disagreements](../../docs/pci/PCI-02/DISAGREEMENTS.md) is repaired.

## 1. Amazon SQS Queue Without Encryption at Rest

`sqs-queue-server-side-encryption-disabled`, level warning

**Rationale.** Amazon SQS stores the message bodies of this queue unencrypted, so a person who gets to the stored data past the API can read them. That needs a second fault, because reading messages through the API still takes permissions. The queue also lacks a barrier for bad queue policies: with encryption on, Amazon SQS refuses to let anonymous callers send or receive messages.

**Remediation (ours).** Enable SSE-SQS, which needs no key management, or SSE-KMS where you need control over key access. With SSE-KMS, give producers and consumers the KMS permissions first. Existing messages in the queue are not encrypted afterwards.

## 2. SES Identity Without Automatic DKIM Signing

`ses-identity-dkim-not-enabled`, level warning

**Rationale.** Amazon SES does not sign the mail of this identity, so receivers have no signature from it that tells real mail from mail in which somebody forged your domain as the sender. A forgery still has to get past other checks, because receivers can also use SPF and DMARC. Signatures that your application adds itself are not visible to this rule, and a separate one deals with the verification of DKIM.

**Remediation (ours).** Enable Easy DKIM with a 2048-bit key for the domain and publish the three CNAME records in DNS. Add SPF and a DMARC policy so that receivers reject forged mail.

## 3. S3 Bucket Without Active Versioning

`s3-bucket-no-versioning`, level warning

**Rationale.** If a person or a program overwrites or deletes an object by mistake, Amazon S3 can lose its last content for good, because new objects in this bucket get no versions of their own. Versions from an earlier time are still there if versioning was only suspended. How bad a loss is depends on other copies or a way to create the data anew, which the rule cannot see.

**Remediation (ours).** Enable versioning, and add a lifecycle rule that expires old versions and incomplete uploads to control cost. Versioning can later be suspended but not removed. Record an exception for buckets with data that can be recreated.

## 4. DB Snapshot Shared With Every AWS Account

`rds-snapshot-public`, level danger

**Rationale.** Anyone with an AWS account can copy this DB snapshot or restore a DB instance from it, and then read the data that it holds. No key is needed for that, because Amazon RDS lets only unencrypted snapshots be public. Whether somebody already has a copy cannot be seen here, and sharing with single accounts is a separate question.

**Remediation (ours).** Remove "all" from the restore attribute of the snapshot and share only with named accounts. Encrypt snapshots with a customer managed KMS key, because such snapshots cannot be made public. Assume the data was copied while it was public: rotate credentials stored in it and assess the exposure.

## 5. Redshift Parameter Group That Permits Connections Without TLS

`redshift-parameter-group-ssl-not-required`, level danger

**Rationale.** A cluster with this parameter group also accepts clients that connect without TLS, which Amazon Redshift calls SSL. Somebody who can listen on the network between such a client and the cluster can read what they exchange, such as queries and their results. The finding does not tell which clusters have this group, or whether any client leaves out TLS in practice.

**Remediation (ours).** Set require_ssl to true in a custom parameter group, associate it with the cluster and reboot the cluster. Before that, confirm in the connection log that all clients connect with TLS.

## 6. CloudTrail Trail Without Log File Integrity Validation

`cloudtrail-no-log-file-validation`, level danger

**Rationale.** Somebody who can write to the bucket of this trail can change or delete log files, and CloudTrail gives you no means to prove it later. An investigation then has to rely on logs that may be false or incomplete. With validation, a person who runs the check can see that something is wrong, but nobody is stopped from doing it.

**Remediation.** First check that programs which read the bucket can deal with digest files, because CloudTrail adds one every hour in a folder of their own. Then edit the trail in the CloudTrail console and turn on <b>Enable log file validation</b>, or set <code>EnableLogFileValidation</code> through the API. Log files that were delivered earlier stay without proof. The setting itself checks nothing, so validate the files regularly, for example with the AWS CLI.

## 7. Region Without the Expected Metric Filter for Root User Activity

`logs-no-alarm-root-usage`, level danger today, warning approved (L5)

**Rationale.** In this Region, no metric filter has the exact text from the CIS AWS Foundations Benchmark for watching the root user. If nothing else watches for it, a person who signs in as root, with unrestricted access to the account, can stay unnoticed for longer. The rule compares text and nothing more, so it misses a filter with the same purpose but different wording, and it says nothing about alarms.

**Remediation.** First check whether a filter with another text, or one in another Region, already covers the root user; if so, record an exception. Otherwise open the log group of your trail in the CloudWatch console, choose <b>Create metric filter</b>, and enter the pattern that AWS gives for the control <code>CloudWatch.1</code> without any change. The filter counts only events that arrive after you create it. It sends no message by itself, so create an alarm for its metric as well.

## 8. Security Group With _ARG_0_ (_ARG_1_ _ARG_2_) Allowed From Any Address

`ec2-security-group-opens-known-port-to-all`, level danger

**Rationale.** The source of this rule, alone or together with others in the same permission, covers all IPv4 or all IPv6 addresses, so the security group lets anyone send traffic to <code>_ARG_1_</code> port <code>_ARG_2_</code>. A stranger can contact the service there, normally _ARG_0_, and ask it for data, try passwords or look for flaws. Whether something behind the group can really be reached is not checked: the group may be unused, its resources may have no public address, or a network ACL may block the traffic.

**Remediation.** First find out who needs this port, because everybody else loses access and open connections can break at once. In the Amazon EC2 console, open the security group, choose <b>Edit inbound rules</b>, and change the source to the addresses that need access. To allow another security group instead, add a new rule for it and delete this one. If the rule covers a range of ports, check the other services in the range too.

## 9. IAM User With a Console Password but No MFA Device

`iam-user-without-mfa`, level danger

**Rationale.** Whoever learns the password of this user can open the AWS Management Console in the name of the user, because no device has to confirm the sign-in. A fake web page is enough to get such a password. The finding covers IAM users only, not the root user and not people who use IAM Identity Center or an external identity provider instead.

**Remediation.** Ask first whether the person still needs the console. If not, open the user in the IAM console and disable access under <b>Manage console access</b> on the <b>Security credentials</b> tab; access keys continue to work. Otherwise choose <b>Assign MFA device</b> on the same tab, together with the person, who must have the device at hand. Add a second device as well, because a person who loses the only one can no longer sign in.

## 10. Allow Statement With NotAction in an Inline Policy of an IAM _ARG_0_

`iam-inline-policy-allows-NotActions`, level danger

**Rationale.** The statement gives this IAM _ARG_0_ every action that fits its <code>Resource</code>, except those that it lists under <code>NotAction</code>. That includes actions which AWS adds later, so the IAM _ARG_0_ can gain powerful rights that nobody chose and that the policy does not show. The grant can still be small if <code>Resource</code> or <code>Condition</code> narrows it, which this rule does not examine.

**Remediation (ours).** Replace NotAction with an explicit Action list of what the identity needs. To exclude actions from a broad grant, use a separate Deny statement: an Allow with NotAction also grants every action AWS adds later.
