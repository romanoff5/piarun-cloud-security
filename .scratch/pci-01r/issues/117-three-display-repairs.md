# 117 — AWS: three places where the report shows something wrong

Status: done
Phase: PCI-06. Size: S. Blocked by: nothing. Started by the owner on 2026-12-31 (E-92).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Before and after

No finding of our rulesets changes.

| | Before | After |
|---|---|---|
| [X-87](../../../docs/pci/PCI-02/DISAGREEMENTS.md) | The display filter for security groups that admit a public network listed private ones such as `172.20.0.0/16` | It uses the shared condition with the three whole ranges of RFC 1918 |
| X-88 | The display filters for roles of Amazon EC2 and AWS Lambda left out a role whose trust policy names several services in a list | One of them is enough. `ec2.amazonaws.com.cn` counts as Amazon EC2 |
| X-117 | An account without a password policy of its own had the minimum length `1`, and the report said that passwords with one character are possible | The length is `8`, and the report says what [AWS](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_passwords_account-policy.html) asks for by default |

## Who wrote what

The separate writer changed the two filters, from a [requirement](../../pci-06/display-filters-requirement.md), with [notes](../../pci-06/display-filters-notes.md). The collector, the note in the report and the tests are from the session that wrote the requirement.

## Limits

- **A ruleset of a user with a minimum length of 8 or less** does not report an account without a password policy any more. That is right, because AWS asks for 8 there.
- The four fields for kinds of characters stay `false`: AWS asks for three of four, but for none in particular.
- A report from before this change still has the length `1`. The note about the default stands next to it, if the report knows that there is no policy.
- The filter for networks lists others that are not public either, such as `fd00::/8` or `100.64.0.0/10`. We found no page of AWS about the name of AWS Lambda in the Regions of China.

## Rollback

Revert the commit. No format changes.
