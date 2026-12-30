# Notes for ticket 37, messaging and certificates

Written 2026-12-30. The files in `out/37/` and `out/37/step-2/` are the final versions.

## Please look at these first

1. **Given remediation of `ses-identity-world-policy` does not fit Amazon SES.** *(Corrected, see "Correction of points 1 and 2" at the end: the keys are fine, only the advice on IAM Access Analyzer is wrong.)*
   - It advises `aws:PrincipalOrgID`, `aws:SourceArn` or `aws:SourceAccount`. The SES page on policy elements says that SES implements only these AWS-wide keys: `aws:CurrentTime`, `aws:EpochTime`, `aws:SecureTransport`, `aws:SourceIp`, `aws:SourceVpc`, `aws:SourceVpce`, `aws:UserAgent`, `aws:VpcSourceIp`. None of the three is there.
   - It advises IAM Access Analyzer. SES identities are not in its list of supported resources; SNS topics and SQS queues are.
   - For the same reason the shared condition for `Condition` can call an SES statement limited because of a key that SES does not implement. This is a case of a missed problem.
2. **SES and `*`.** *(Corrected, see the same section: AWS has an example with `*`.)* The same page names as valid principals an account ID, a role ARN, a user ARN or an AWS service, and not `*`. I did not find a page that says whether SES accepts a policy with `*`. If it does not, the rule flags nothing.
3. **Given remediation of the ACM rule is outdated.** It says to turn logging on with `update-certificate-options`. AWS calls the parameter deprecated, and the page of the operation says that it can now change only the validation method and the export option. The remediation is also a complete command, which the guide does not want. My rationale says that AWS no longer offers the choice, so the two do not fit well together. The question is whether the rule still has a purpose.
4. **Given remediation of `ses-identity-dkim-not-verified`.** It says that SES stops looking after 72 hours. The API page says only that the detection can take up to 72 hours. I found no source for "stops". It also speaks only of CNAME records; an identity with its own key (BYODKIM) uses a TXT record.

## Who is "everyone"

| Service | What the pages say | What the text says |
|---|---|---|
| SQS | The guide has examples that give a permission to all users and calls them anonymous users | "can include anonymous callers without an AWS account" |
| SNS | The guide warns of topics that anyone on the internet can read or write. It has no example for anonymous callers. The IAM page says in general that `*` in a resource-based policy includes anonymous users | "strangers on the internet". Nothing about callers without an account |
| SES | A delegate sender is an AWS account, a role, a user or an AWS service. The senders use credentials | "a stranger with an AWS account" |

For SQS I wrote "can", because a queue with encryption at rest refuses anonymous requests to send and to receive.

## Rules

### acm-certificate-with-transparency-logging-disabled
- `acm-concepts`: public log, some browsers want an entry, no opt-out any more, Amazon N2 certificates are not logged.
- `API_CertificateOptions`: parameter deprecated, values `ENABLED` and `DISABLED`.
- `acm-amazon-n2-characteristics`: for Amazon N2 certificates ACM accepts a preference and ignores it. So the value tells nothing about them, whether it is `ENABLED` or `DISABLED`.
- Also read: `API_UpdateCertificateOptions`, `API_CertificateDetail`, `acm-bestpractices`, `acm-amazon-n2-certificates`.

### ses-identity-dkim-not-verified
- `send-email-authentication-dkim-easy`: until SES has confirmed the DNS records, mail can go out without a signature.
- `API_IdentityDkimAttributes`: the five values of the status. **The status applies only to domains and not to email addresses**, and `DkimEnabled` is `true` by default.
- `troubleshoot-dkim`: signing ends if the records disappear.
- `send-email-authentication-dmarc`: SPF as another check.
- So an identity that is an email address can be flagged although there is nothing to verify. The requirement has no exception for it, so I made none. The rationale says that the status means nothing there. Please consider an exception, if the results tell the type of an identity.
- `notEqual` is used on purpose: it is met without a value, as the row "Insecure" wants.

### ses-identity-world-policy
- `sending-authorization`: others send from your identity with their own SES accounts.
- `sending-authorization-policy-examples`: keys of SES such as `ses:FromAddress` and `ses:Recipients`. The rule does not take them for a limit; the last sentence of the rationale covers that.
- `sending-authorization-overview`: who a delegate sender can be; mail of a delegate sender gets the DKIM signature of the owner if Easy DKIM is on.
- `reference_policies_elements_principal`: `*` in a resource-based policy.
- Also read: `policy-anatomy` (see 1 and 2), the page on creating a policy, types of credentials, `API_SendRawEmail`.
- The account of the sender has to be out of the SES sandbox to reach addresses that are not verified. The text does not say so.

### sns-topic-world-policy
- `sns-security-best-practices`: no public topics, no `*`.
- `sns-access-policy-language-api-permissions-reference`: all eight actions are valid in a topic policy, and what each does.
- `reference_policies_elements_principal`: as above.
- Also read: use cases and key concepts of SNS policies, API pages for `Subscribe`, `GetTopicAttributes`, `ListSubscriptionsByTopic`.

### sqs-queue-world-policy
- `sqs-security-best-practices`: no public queues, no `*`.
- `sqs-basic-examples-of-sqs-policies`: permissions for anonymous users.
- `sqs-api-permissions-reference`: names of the actions.
- Also read: overview of access management (none of the seven actions is among those that other accounts cannot use), encryption at rest, API pages for `PurgeQueue`, `ChangeMessageVisibility`, `DeleteMessage`, `GetQueueUrl`, `GetQueueAttributes`.
- `DeleteMessage` and `ChangeMessageVisibility` need the receipt handle that comes with a received message. A stranger with only this one action needs a handle from elsewhere. The text says "can"; the level "danger" for the two alone seems high to me.

## Requirement and guide

- **First question** for SNS and SQS: a statement below `Policy` exists only if `Policy` has a value. So the question decides nothing. I wrote it because the requirement names it, although point 3 of the guide speaks against it.
- **Statements with another condition are flagged**, for example with `aws:SourceIp`. Then not everyone can call the action. The title says what the principal is, and the last sentence of the rationale names this case.
- **Step 1 and step 2 can differ.** The shared conditions look only at names of keys and operators and not at values. RULE-FORMAT.md does not list what `allowsEveryone` takes for a limit, so I cannot say for which keys the outcomes differ. The texts hold for both.
- The titles follow the pattern that the guide gives as an example.

## Checks

- Evaluator written from RULE-FORMAT.md and point 9 of the guide, with the shared files of `out/108/conditions/`, not the engine of the product: 1017 cases, no failure. All 17 actions ran in both steps, with `*` in the action, `NotAction`, `Deny`, other principals, conditions, and `null` and absent entries. My `allowsEveryone` is an approximation: only clear cases were tested, and none with `aws:SourceIp`.
- For DKIM, all 28 pairs of the two fields, each also with `null` and absent.
- List "Before you hand it over": gone through for each file. The texts of the policy rules were read with each action.
- Six words in a row: no match with 55 AWS pages. In this folder only the pattern of the title in the guide.

## Separation

- Read: this folder and `docs.aws.amazon.com`. Nothing on `nist.gov` was needed. Not opened: the shared notes folder, the product, Scout Suite. A temporary folder held my test script, which is deleted.
- **From training I recognise** the five file names, and the `key` patterns with `world` and `policy`, as those of Scout Suite.
- I vaguely remember that the policy rules there ask for `Effect`, the action, the principal and the condition with shared files. Step 1 has the same parts because the requirement names them, so it can be close or equal. The ACM condition has only one possible form, and the DKIM condition hardly another.
- I remember no rationale of these rules well enough to repeat it, and used none. I cannot prove this; somebody who may read the old files should compare the titles and step 1.

## Second version of the ACM title, 2026-12-30

- The first title of `acm-certificate-with-transparency-logging-disabled` was too close and is replaced by "ACM Certificate With a Recorded Opt-Out From Public Logs". Rationale, references and condition are unchanged.
- "Recorded" is there on purpose: the value `DISABLED` is what ACM has stored. It does not show that the certificate is missing in a log.
- The first title used the words of the field and of the file name. I had not recognised it as a title of Scout Suite.
- Answer received: the conditions of both steps give the same outcomes in the engine of the product.

## Correction of points 1 and 2, 2026-12-30

Points 1 and 2 at the top were partly wrong. I had taken the page on policy elements (`policy-anatomy`) as complete, and had read `sending-authorization-policy-examples` without comparing the two. Both pages were opened again:

- **Keys.** The page with the examples limits an organization with `aws:PrincipalOrgID`, and Amazon Cognito as sender with `aws:SourceAccount` and `aws:SourceArn`. It also says that any AWS-wide key can be used. `policy-anatomy` still lists only eight keys, without these three, so the two pages of AWS contradict each other. I follow the examples. The case of a missed problem in the third part of point 1 falls away with this.
- **`*`.** The example for an organization has `"Principal": "*"`, so `*` is a principal that SES knows. The example always has the condition with it. I found no example of `*` without a condition, and did not try it in an account.
- **Still right:** SES identities are not among the resource types of IAM Access Analyzer.

New text in `out/37/remediation/ses-identity-world-policy.json`, only the field `remediation`:

- Advice in the order of the requirement: name the senders, then the organization, then a service. What can break stands in the second sentence and not in the first, because the requirement wants the names first.
- The **Authorization** tab is named in `managing-policies` and `sending-authorization-identity-owner-tasks-policy` of the SES guide. Neither is in the `references` of the rule, which stay as they are.
- A statement changed in one of the three ways is no longer flagged in step 1: either the principal is not everyone, or the condition has a key of the shared file. In step 2 this depends on what `allowsEveryone` takes for a limit.
- The text names no action, so it holds for `SendEmail` and `SendRawEmail`.
