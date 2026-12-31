# Requirements for the texts in rulesets and the names of arguments

[Ticket 38](../pci-01r/issues/38-rulesets-profiles-filters.md), 2026-12-31. For the writer, with the [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md) and [RULE-FORMAT.md](../../docs/pci/RULE-FORMAT.md). The specifier has read the inherited files. Nothing here quotes or describes an inherited text.

Write one file, `out/38/texts.json`, with three objects: `about`, `titles` and `arguments`. The keys are those of the tables. No conditions, no rule files.

## `about`: what a ruleset is for

One or two sentences, up to 250 characters, plain text without HTML. The report shows it below the name of the ruleset. Do not write numbers of rules, because they change. Use the words of the glossary.

| Key | Facts |
|---|---|
| `default` | Used if the user names no ruleset. It has rules for all AWS services that the scanner reads. A few are off: they are about choices that many accounts make on purpose, or they need a list from the user, such as the networks that belong to the company |
| `detailed` | Used with `--ruleset detailed`. Nearly the same rules, and more of them are on: single types of alarms, kinds of characters in the password policy, types of instances, wider rights of roles. So it has more findings that need a decision of the reader |
| `cis-1.2.0` | Rules that relate to controls of the CIS AWS Foundations Benchmark, version 1.2.0. Not every control has a rule, and a clean result proves no compliance. The version is old; the product has a profile for parts of version 7.1.0 |
| `filters` | No findings: a choice of resources that the reader can show alone in the report, such as roles that another account can assume |

## `titles`: arguments of `s3-bucket-world-acl`

The third argument names what a grant in a bucket ACL means. No report shows it today, because the title of the rule uses the first two; a ruleset has it for people who read the file. Up to 60 characters, a phrase as in a title. All eight have to be different.

`AllUsers` is anyone on the internet, `AuthenticatedUsers` is everybody with any AWS account. Source: https://docs.aws.amazon.com/AmazonS3/latest/userguide/acl-overview.html

| Key | Meaning |
|---|---|
| `AllUsers read`, `AuthenticatedUsers read` | The group can list the objects of the bucket |
| `AllUsers write`, `AuthenticatedUsers write` | The group can store new objects in the bucket |
| `AllUsers read_acp`, `AuthenticatedUsers read_acp` | The group can read the ACL of the bucket |
| `AllUsers write_acp`, `AuthenticatedUsers write_acp` | The group can change the ACL of the bucket |

## `arguments`: names of arguments for people

`arg_names` in a rule file tells somebody who writes an own ruleset what to put there. It has no influence on the scan. Up to 50 characters, a phrase, with an example or the possible values if that helps. The same meaning gets the same words. The key is the file and the place of the argument, counted from 0.

| Keys | Meaning | Values |
|---|---|---|
| `s3-bucket-world-policy-arg:0`, `s3-bucket-world-policy-star:0` | Short name of an action, used in the rule ID | `Get`, `Put` |
| `vpc-custom-network-acls-allow-all:0`, `vpc-default-network-acls-allow-all:0`, `vpc-subnet-with-bad-acls:0`, `vpc-subnet-with-default-acls:0` | Which way the traffic goes | `ingress`, `egress` |
| The same four files, `:1` | Which end of the connection the entry of the ACL names; it follows from the argument before | `source`, `destination` |
| `ec2-instance-types:0` | A name for the list, used in the rule ID | `beefy` |
| `ec2-instance-types:1` | The list of instance types that are reported | `["g3.4xlarge"]` |
| `ec2-instance-type:0` | The one instance type that is reported | `t2.micro` |
| `iam-inline-policy-allows-NotActions:0`, `iam-inline-policy-allows-non-sts-action:0`, `iam-inline-policy-for-role:0`, `iam-inline-policy-allows-full-privileges:0` | Whose inline policies are checked | `user`, `group`, `role` |
| `iam-user-no-key-rotation:0` | Which access keys are checked | `Active`, `Inactive` |
| `iam-user-no-key-rotation:1` | After how many days a key is reported | `90` |
| `iam-unused-credentials-not-disabled:0` | After how many days without use a credential is reported | `90` |
| `iam-password-policy-expiration-threshold:0` | The highest age of a password in days that is no finding | `90` |
| `iam-password-policy-minimum-length:0` | The smallest minimum length that is no finding | `14` |
| `iam-user-with-policies:0` | Which policies at a user are checked | `inline`, `managed` |
| `iam-user-with-policies:1` | The field of the user that lists them | `inline_policies`, `policies` |
| `ec2-security-group-opens-known-port-to-all:0`, `ec2-security-group-opens-known-port-to-all-in-use:0`, `ec2-security-group-opens-known-port-to-all-not-used:0`, `ec2-security-group-opens-plaintext-port:0` | What usually answers on the port, used in title and rule ID | `SSH`, `Oracle DB` |
| The same four files, `:1`, and `ec2-security-group-opens-port-to-all:0` | Protocol of the transport layer | `TCP`, `UDP` |
| The same four files, `:2` | The port | `22` |
| `ses-identity-world-policy:0`, `sns-topic-world-policy:0`, `sqs-queue-world-policy:0` | The action of this service that the policy allows, without the prefix of the service | `Publish` |

Notes go to `out/38/NOTES.md`: what you asked, what you found, which pages you read.

## Corrections and an addition

The examples of three rows were imprecise, and the writer corrected the names: `Get` and `Put` are not the only actions, the ports of `ec2-security-group-opens-plaintext-port` are those of protocols without encryption such as Telnet, and SES and SQS have actions of their own, `SendEmail` and `SendMessage`.

One more title, `rule_titles`: `rds-instance-ca-certificate-deprecated`. It was our own, from before PCI-06, and too close. Facts: the server certificate of an RDS DB instance was issued by the CA `rds-ca-2015` or `rds-ca-2019`. Both are out of date, and clients that verify the certificate can fail to connect. The rule judges only the name of the CA, not the date on which a certificate expires. Source: https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/UsingWithRDS.SSL.html
