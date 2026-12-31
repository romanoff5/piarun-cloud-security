# Notes for ticket 117

Written 2026-12-31. Two display filters, started from `given/117/`.

## `args` for the ruleset

| Entry | `args` |
|---|---|
| EC2 | `["EC2", ["ec2.amazonaws.com", "ec2.amazonaws.com.cn"]]` |
| Lambda | `["Lambda", "lambda.amazonaws.com"]`, as today |

The filter and the EC2 entry belong together. With today's text for EC2, lists are listed already, but the name for China is not.

## What changed

| File | Change |
|---|---|
| `ec2-security-group-with-public-cidr-grant.json` | The condition includes `conditions/ip-not-in-private-space.json` of ticket 108, which fits as it is. New description: "Security Groups With Sources Outside the RFC 1918 Ranges" (56 characters) |
| `iam-role-for-service.json` | `Principal.Service` is asked with `containAtLeastOneOf` instead of `equal`. Nothing else |

- "Some Private Ranges" was there because two ranges were too small. Now all three are complete, so the description names them.
- It does not say "public": other networks that are not public, such as `fd00::/8` of IPv6 or `100.64.0.0/10`, are listed too, as the table asks.

## Open question

**Lambda in the Regions of China.** I found `ec2.amazonaws.com.cn` on an AWS page, but no page that says which name Lambda has there. The requirement does not name one either, so I added none. If it is `lambda.amazonaws.com.cn`, such roles are not listed until the second argument is a list with both names.

## Limits

- AWS also has names with a Region, `service-name.region.amazonaws.com`. For trust policies it recommends the name without one. A role that trusts only a name with a Region is not listed.
- `edgelambda.amazonaws.com` alone is not listed for Lambda. The AWS example for Lambda@Edge has both names in one list, and this is listed now.
- A `Condition` in the trust policy is not looked at, as before.

## Checks

- 171 cases in an evaluator of my own, written from RULE-FORMAT.md; no difference. **Not** the engine of the product. All rows of both tables are in it, and the addresses just inside and outside of each range.
- Of the networks tried, only these five changed against the given file, from listed to not listed: `172.16.0.0/12`, `172.20.0.0/16`, `172.31.255.255/32`, `192.168.0.0/16`, `192.168.7.0/24`.
- `Principal` as the text `*` is not listed, because RULE-FORMAT.md says that a text has no entries. Please look at this one in the engine: if `withKey` gives no answer for a text there, it is unknown.
- `path`, `display_path`, `dashboard_name` and `key` are as given. Line ends are LF; the given files have CRLF.

## Pages read, 2026-12-31

- IAM User Guide, `Principal`: <https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_principal.html>
- Amazon EC2 Auto Scaling, roles for instances (`ec2.amazonaws.com.cn`): <https://docs.aws.amazon.com/autoscaling/ec2/userguide/us-iam-role.html>
- AWS Lambda, execution role: <https://docs.aws.amazon.com/lambda/latest/dg/lambda-intro-execution-role.html>
- Amazon CloudFront, Lambda@Edge permissions: <https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/lambda-edge-permissions.html>
