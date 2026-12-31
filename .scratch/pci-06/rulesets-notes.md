# Notes for ticket 38: texts in rulesets and names of arguments

One file, `out/38/texts.json`: 4 texts in `about`, 8 in `titles`, 40 in `arguments`, and one in `rule_titles`.

## Corrections

Six lines in `arguments`, because the examples in the requirement were imprecise:

- `s3-bucket-world-policy-arg:0` and `s3-bucket-world-policy-star:0`: `Get` is only an example now, because `Delete` and `List` exist too.
- `ec2-security-group-opens-plaintext-port:0` and `:2`: `Telnet` and `23` instead of `SSH` and `22`, because this rule is about protocols without encryption.
- `ses-identity-world-policy:0` and `sqs-queue-world-policy:0`: `SendEmail` and `SendMessage` instead of `Publish`. To stay within 50 characters, they say "without prefix". The line for SNS still says "without its prefix", because it was to stay as it is.

## Added later

- `rule_titles` has a new title for `rds-instance-ca-certificate-deprecated`: "RDS DB Instance With a Server Certificate From the 2015 or 2019 CA". It names the CA and does not say that the certificate has expired, because the rule does not look at the date. `UsingWithRDS.SSL.html` lists only the newer CAs. That `rds-ca-2019` expired in August 2024 is on `UsingWithRDS.SSL-certificate-rotation.html`. Neither page names `rds-ca-2015`; this CA is from the message that asked for the title.

## Answered questions

No question is open.

1. **Titles for `s3-bucket-world-acl`:** the title need not say that S3 Block Public Access or disabled ACLs can make the grant ineffective. The rule says it.
2. **`cis-1.2.0`:** the sentence about the profile for version 7.1.0 is right.

## Choices

- **Limits are "accepted" values.** For days and lengths, the name says which value is still no finding: "Highest accepted ... in days", "Lowest accepted minimum length". So nobody has to guess whether 90 itself is reported.
- **The second argument about network ACLs depends on the first.** The name shows the pairs: `source` with `ingress`, `destination` with `egress`. Another combination would look for a field that the entry does not have.
- **`iam-user-with-policies`** also has a pair: `inline` with `inline_policies`, and `managed` with `policies`. Both names list the values in the same order.
- **`filters`** says that a selection is not a finding, because a reader could take the list for a problem.
- `such as` stands before an example, and a colon before a complete list of values.

## Checks

- The keys were compared with the tables of the requirement by a program: none is missing, and none is extra.
- Longest texts: `about` 240 of 250 characters, `titles` 52 of 60, `arguments` 50 of 50. All eight titles are different.
- The same meaning has the same words, apart from the examples and the one word named under "Corrections".
- No six words in a row are also in the requirements, the guide, my earlier files or the pages below.
- Nothing was tried in the product.

## Pages read

On 2026-12-31: `acl-overview.html` of Amazon S3, and `nacl-rules.html` of Amazon VPC. For the added title, the two pages of Amazon RDS named above. The first two confirm the table: the four permissions for a bucket, both groups, and that an inbound rule has a source and an outbound rule a destination.

## What I remember of old texts

I know the names of the files and of values such as `beefy` from the original project. I remember none of its texts about rulesets or arguments, looked nothing up, and used none of them.
