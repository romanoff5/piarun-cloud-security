# 119 — AWS: a security group can have any name

Status: done
Phase: PCI-06. Size: S. Blocked by: nothing. Started by the owner on 2026-12-31 (E-95).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Before and after

[X-119](../../../docs/pci/PCI-02/DISAGREEMENTS.md), rules `ec2-unused-security-group` and `ec2-default-security-group-in-use`.

| Security group | Before | After |
|---|---|---|
| Its whole name is `unknown`, `failed`, `denied`, `partial`, `unavailable` or `n/a`, in any case | The name counted as not read. The finding was incomplete, also for all other groups of the account | A name like any other. The finding is complete |
| Its name has no value, is empty or is no text | Incomplete | Incomplete |
| Another field of the proof was not read | Incomplete | Incomplete |

No group is reported that was not reported before, and none is missing. Only the statement about the proof changes.

## Cause and repair

The proof of a rule names a type for each field. The type `string` takes these six words for a value that could not be read, because collectors store them in place of one. That is right for a status and wrong for a name that a customer chose.

The [new type `text`](../../../docs/modernization/RULE_EVIDENCE.md) takes every text that is not empty. `recorded` was no choice: it also takes null, and then a name that was not read would count as read. `string` does not change.

## The same fault elsewhere

Asked for with this ticket. **No other rule has it.** Three checks:

- In seven synthetic accounts, every text in a field for a name, a description, a prefix or the value of a tag was replaced, one after the other, first by a plain word and then by `unknown` and `failed`; 247 texts. The scan ran each time, and the answers of all rules were compared.
- For all 357 entries of AWS rules with a proof, on data made from their conditions, the same with twelve words; 12,360 comparisons.
- Every field that a condition or a proof compares with such a word was read. All of them are set by AWS or by a collector.

The measurement found the two rules by itself. Three more fields that depend on a customer also have the type `string`. They cannot be one of the words, so nothing changes there:

| Rule | Field | Why not |
|---|---|---|
| `route53-domain-transferlock-not-authorized` | Name of a domain | It has a dot |
| `s3-access-grants-broad-write-review` | Scope of a grant | It begins with `s3://` |
| `s3-bucket-no-logging` | Target of the logs | The collector writes the bucket, `/` and the prefix |

## Who wrote what

The separate writer changed the two rules, from a [requirement](../../pci-06/group-name-requirement.md), with [notes](../../pci-06/group-name-notes.md). The type in the engine, its description and the tests are from the session that wrote the requirement.

## Found, not repaired

X-121, found by the writer: `ec2-default-security-group-in-use` can call a default group secure although a possible user of it was not read. Open, for the owner.

## Limits

- Names of tags, which are keys in the results, were not replaced. The collectors of services outside of the seven accounts were not run; their rules are in the second check.
- No live account was scanned.

## Rollback

Revert the commit. The type and its two uses belong together.
