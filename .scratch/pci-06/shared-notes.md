# Notes for the shared conditions and display filters

Written 2026-12-30 for ticket 108.

## Questions

1. **File 1, a network without a permission.** `0.0.0.0/0` and `::/0` are met everywhere. Any other network, such as `10.0.0.0/8`, is **unknown** if the permission of the security group is not there, because our question then has no list. The row "Not met" says "any other network". Is unknown right here? I left it, because nobody can tell without the permission.
2. **File 10, how to read "Met".** I read it as: `ingress`, and (one of the two ranges, or `ALL`). So `egress` with `ALL` is not met. The other reading would flag it.
3. **Files 1 and 10, path of the rule.** They ask at `rules.id`. A rule or filter whose own path says `rules.ingress`, as `given/` does for filter 12, does not begin like that, and `id` then means all entries. Such a rule cannot use the two files as they are. Is there one?
4. **File 9, names of the ARN operators.** The table says "exactly as written" only for the text operators. I ask for the ARN operators exactly as written too.

## Further file

`conditions/policy-condition-operator-has-limiting-key.json` asks: does the `Condition` have the operator `_OPERATOR_`, and does this operator have one of the 18 keys, in any case of the letters? File 9 includes it six times. The includer replaces two names: `_CONDITION_`, the path of the `Condition`, and `_OPERATOR_`.
The name is not `_STATEMENT_` on purpose. If an engine replaces a text everywhere, the outer include would also change the list of names in the inner one, and the inner file would keep its placeholder. My first version had this fault, and the evaluator found it.

## Files

| File | Remarks |
|---|---|
| 1 | Two questions with "or": the network is one of the two that are everything, or our question. AWS returns networks of a security group in one normal form, so the two texts are enough |
| 2, 3 | The path ends in `.`, because without it the path gives the name of the group. They work for a rule on the group and for one on something below it |
| 4 | Asks only for `Association.PublicIp`, as the table says. A public address of IPv6 is not seen |
| 5 | Region and VPC come from the names in the `ec2` path. `moreThan` `0` instead of "not equal", because a missing number has to be unknown. `SubnetId` with `null` is unknown; the table does not name this case. A rule with a lower number that denies traffic is not seen, because AWS evaluates the lowest number first |
| 6 | One question. `10.0.0.0/7` is met, because only a part of it is private |
| 7 | `Principal` is asked with `equal` and `withKey` and not with `containAtLeastOneOf`. RULE-FORMAT.md does not say clearly whether an object is another type (unknown) or a list with one element (not met) for that operator. With the two questions it does not matter. A list with the text `AWS` as an element, which is no valid principal, would be unknown |
| 8 | A resource that ends with `:*`, such as `arn:aws:s3:::*`, is not met, although it stands for all buckets. A statement with `NotResource` is not met. Both follow the table |
| 9 | See below |
| 10 | See question 2 |
| 11 | Only files 4 and 5 |
| 12 | The description says "Some Private Ranges" and not "public", because `172.17.0.0/16` is listed and is private. The file name says "public". The exact ranges did not fit into 60 characters together with the resource |
| 13 | `*` in `AWS` is listed for `cross`, because it belongs to no account. A statement with principals of both kinds is listed by both filters. A `Condition` is not looked at |
| 14 | A list is not listed, also a list with one service |
| 15 | Two questions, because `true` alone would make an absent entry unknown |

### File 9: what the names do

The keys and operators are as the table has them. For decision C:
- `aws:ResourceTag` never decides anything. The real key has a tag name behind it, `aws:ResourceTag/tag-key`, and the question asks for the whole name.
- `aws:ViaAWSService` appears in the AWS examples with a Boolean operator, not with a text operator.
- `aws:SourceOwner` is not on the page of global keys. The Amazon SNS guide has it.
- The values are not looked at. `StringLike` with `*`, or an ARN operator with `*`, counts as a limit.
- Operators with `IfExists` are not recognised, so such a statement is met.
- `aws:SourceIp`, `aws:SourceVpc`, `aws:SourceVpce`, `aws:SourceOrgID` and `aws:SourceOrgPaths` are not in the table.

## Pages read, 2026-12-30

- `docs.aws.amazon.com`, IAM User Guide: global condition keys; condition operators; `Condition` (names of keys do not depend on case); single-valued and multivalued keys; IAM and AWS STS condition keys (`iam:PassedToService`); `Principal` (`*`, object with `AWS` or `Service`, lists); `Resource`.
- `docs.aws.amazon.com`, other: AWS KMS condition keys; use cases for Amazon SNS access policies (`aws:SourceOwner`); basics and rules of network ACLs (numbers 1 to 32766, lowest first, one network ACL for each subnet); `IpRange` in the Amazon EC2 API (normal form of networks); website hosting in Amazon S3.
- `rfc-editor.org`: RFC 1918, section 3 (the three ranges).

## Checks

- An evaluator written from RULE-FORMAT.md, with real nested data, paths, `_GET_VALUE_AT_`, and includes in includes. **Not** the engine of the product. 630 cases, no failure. All rows of all tables are in it, with `null` and absent entries.
- Each case ran in four ways, for two points where RULE-FORMAT.md is not clear: an object for `containAtLeastOneOf`, and `withoutKey` on something that has no value. The outcome was always the same. Includes were tried with both ways to replace names (question of the further file above).
- File 5: two Regions, two VPCs and two network ACLs, with the same names everywhere. For each of the eight places, only the right network ACL was open, and then only the right one was closed. A changed copy with a fixed Region, VPC or network ACL failed in four of the eight places, so the data notices a wrong one.
- File 9: each of the 18 keys with each of the six operators, in three ways to write the letters.

## Separation

- Read: only files in this folder and the pages above. No product, no Scout Suite, no history, and not the shared notes folder. The test scripts were in a temporary folder and are deleted.
- **From training I recognise as Scout Suite:** the names of most of the ten condition files and five filters, and the use of `_STATEMENT_`, `_ARG_` and `_GET_VALUE_AT_`.
- **Form that I vaguely remember:** a nested `_GET_VALUE_AT_` for the network ACL (file 5), questions for `Principal` and `Principal.AWS` with "or" (file 7), a long list of operators and keys (file 9), direction and ports (file 10), and `Effect`, action and principal in the role filters (13 and 14). I wrote from the tables and used no remembered text.
- Files 2, 3, 4, 6, 12 and 15 ask one or two questions that the table fixes, so they can be equal to inherited ones. The same is likely for parts of 10, 13 and 14.
- I cannot prove independence from memory. Somebody who may read the old files should compare, first of all files 5, 7, 9, 13 and 14.

## Second version of file 7, 2026-12-30

This section replaces what the table above says about file 7, and answers the questions at the top.

- `policy-statement-any-principal.json`: one question with `containAtLeastOneOf` for `Principal` replaces the two with `equal` and `withKey`. `withKey` also looks at the names in an object, so an object with an entry `*` and without `AWS` was met. Now it is not met, as the changed row says.
- This relies on point 9 of the guide: an object counts as one element that equals no expected text, so the outcome is "not met" and not "unknown". RULE-FORMAT.md does not say this yet.
- Checked with a new small evaluator written from RULE-FORMAT.md and point 9, not with the engine of the product: 30 cases, no failure. New are objects with an entry `*`: alone, without a value, with `Service`, and with `AWS`.
- Still so: a list that has the text `AWS` as an element is unknown. The table says "not met" for any other list. It is no valid principal, and to avoid it would need one more question.
- **Separation:** read were only the changed row, the guide, RULE-FORMAT.md and my own file. An "or" of `Principal` and `Principal.AWS` with this operator is closer to the form that I vaguely remember from Scout Suite than my first version was. It follows from the table and point 9, but it should be compared.
- Answers received: file 1, unknown is right without the permission. File 10, only `ingress`. No rule or filter with `rules.ingress` includes files 1 or 10. File 9, the ARN operators exactly as written. The further file is accepted.
