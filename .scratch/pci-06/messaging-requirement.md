# Requirements for the rules about messaging and certificates

[Ticket 37](../pci-01r/issues/37-rules-messaging-compute.md), 2026-12-30. For the writer, with the [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md) and [RULE-FORMAT.md](../../docs/pci/RULE-FORMAT.md). The specifier has read the inherited rules. Nothing here quotes or describes an inherited text.

- `given/37/<file>.json` has the fields that stay, with a remediation that is ours. The rationale has to fit it.
- Of the eight files, two are the [accepted samples](samples.md) for SQS encryption and SES DKIM signing, and `acm-certificate-with-close-expiration-date` is our own rule. Five are written here.
- Write `description`, `rationale`, `references` and `conditions` for all five.

## 1. `acm-certificate-with-transparency-logging-disabled`

| | |
|---|---|
| Item | A certificate, `acm.regions.id.certificates.id` |
| Field | `Options.CertificateTransparencyLoggingPreference`: `ENABLED` or `DISABLED` |
| Insecure | `DISABLED` |
| Secure | Any other text |
| Unknown | No value |
| Level | warning, `W-LAYER`: without an entry in a public log, the owner of a domain cannot notice a wrong certificate there, and browsers can reject the certificate |
| Limit | AWS calls the field deprecated: a public certificate can no longer be kept out of the logs, except for the kind that AWS names. The rule reads what ACM reports for the certificate, and does not look into a log. Say so, and do not claim that the certificate is missing in the logs |
| Source | https://docs.aws.amazon.com/acm/latest/userguide/acm-concepts.html, https://docs.aws.amazon.com/acm/latest/APIReference/API_CertificateOptions.html |

## 2. `ses-identity-dkim-not-verified`

| | |
|---|---|
| Item | An identity of Amazon SES, `ses.regions.id.identities.id` |
| Fields | `DkimEnabled`: Boolean, Amazon SES signs with DKIM. `DkimVerificationStatus`: text, `Success` if Amazon SES found the DNS records |
| Insecure | `DkimEnabled` is `true`, and the status is not `Success`. **Also if the status is absent or has no value** |
| Secure | `DkimEnabled` is `false`, which has a rule of its own, or the status is `Success` |
| Unknown | `DkimEnabled` has no value, and the status is not `Success` |
| Level | warning, `W-LAYER`: receivers can still use other checks |
| Limit | A status can be temporary: right after the setup, or while DNS does not answer |
| Source | https://docs.aws.amazon.com/ses/latest/dg/send-email-authentication-dkim-easy.html, https://docs.aws.amazon.com/ses/latest/APIReference/API_IdentityDkimAttributes.html |

## 3 to 5. Policies that let everyone in

| | `ses-identity-world-policy` | `sns-topic-world-policy` | `sqs-queue-world-policy` |
|---|---|---|---|
| Item | One statement: `ses.regions.id.identities.id.policies.id.Statement.id` | `sns.regions.id.topics.id.Policy.Statement.id` | `sqs.regions.id.queues.id.Policy.Statement.id` |
| `_ARG_0_`, an action | `SendEmail`, `SendRawEmail` | `AddPermission`, `DeleteTopic`, `GetTopicAttributes`, `ListSubscriptionsByTopic`, `Publish`, `RemovePermission`, `SetTopicAttributes`, `Subscribe` | `ChangeMessageVisibility`, `DeleteMessage`, `GetQueueAttributes`, `GetQueueUrl`, `PurgeQueue`, `ReceiveMessage`, `SendMessage` |
| Written in a policy as | `ses:_ARG_0_` | `SNS:_ARG_0_` | `sqs:_ARG_0_` |
| First question | None | The topic has a value in `Policy` | The queue has a value in `Policy` |
| Level | danger, `D-OPEN` | danger, `D-OPEN` | danger, `D-OPEN`. For `GetQueueAttributes` and `GetQueueUrl` warning, `W-BROAD`: they show the settings or the address of the queue, and no message |
| Source | https://docs.aws.amazon.com/ses/latest/dg/sending-authorization.html and https://docs.aws.amazon.com/ses/latest/dg/sending-authorization-policy-examples.html | https://docs.aws.amazon.com/sns/latest/dg/sns-security-best-practices.html | https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-security-best-practices.html |

| For all three | |
|---|---|
| Insecure | The first question is met, `Effect` is `Allow`, the statement covers the action, its principal is everyone, and its condition does not limit who that is |
| Secure | One of these is not so |
| Unknown | One cannot be decided, and no other one decides |
| Limit | Only this statement is judged. A `Deny` in another statement, or in another policy, can still stop the request |
| Texts | One text for all actions of a file. It has to be true for each: an action that only reads settings lets nobody read a message. A name in `<code>` can use `_ARG_0_` |

**The conditions are needed twice**, because the outcomes may not change in the first step:

- **Step 1**, in `out/37/`: the two shared conditions `conditions/policy-statement-any-principal.json` and `conditions/policy-statement-poor-condition.json`, each with `_STATEMENT_` for the path of the statement.
- **Step 2**, in `out/37/step-2/`: only `conditions`, with the operator `allowsEveryone` for the statement in place of both.

The texts are written once and have to be true for both steps.
