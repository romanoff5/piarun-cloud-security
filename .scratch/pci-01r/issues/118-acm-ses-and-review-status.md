# 118 — AWS: two rules of ACM and SES, and a status for every finding that a person decides

Status: done
Phase: PCI-06. Size: S. Blocked by: nothing. Started by the owner on 2026-12-31 (E-94).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Before and after

| | Before | After |
|---|---|---|
| [X-89](../../../docs/pci/PCI-02/DISAGREEMENTS.md), `acm-certificate-with-transparency-logging-disabled` | Level "warning". The advice was to change a setting, and AWS offers no way to change it any more | Level "review" in `default` and `detailed`. The advice is to look for the certificate in the public logs, and to replace it only if it is missing there. What is found does not change |
| X-91, `ses-identity-dkim-not-verified` | An identity that is one e-mail address was reported, although the status is only for domains | Only domains are reported. The proof of an address says "not applicable" |
| X-91, a domain with the status `Failed` | Reported, but as incomplete: the proof took this word of AWS for a value that could not be read | Reported, with a complete proof |
| X-103 | A finding of level "review" had the status `review` only if its rule depends on a policy | Every one has it, except if data was missing (`incomplete`) or nothing was there to check (`not_applicable`, E-96). [The contract](../../../docs/pci/EXTERNAL-CONTRACTS.md) already said so |

New in the results: `IdentityType` of an SES identity, `Domain` or `EmailAddress`, the names that AWS uses. The report shows it. It comes from the name, so there is no new request and no new permission.

## Why "review" and not retired (X-89)

The value can still mean that a certificate is missing in the public logs. AWS does not say what happened to certificates that were kept out earlier. The rule cannot look into the logs, but a person can.

## Who wrote what

The separate writer changed the two rules, from a [requirement](../../pci-06/acm-ses-requirement.md), with [notes](../../pci-06/acm-ses-notes.md). The collector, the status, the levels, the report and the tests are from the session that wrote the requirement.

## Changed later on the same day (E-96)

The first commit also gave `review` to rules of level "review" that had nothing to check. The owner decided to keep `not_applicable` for them. The second commit does that. In all recorded output, 17 values differ from the first commit, for five rules of IAM and S3, and all go from `review` back to `not_applicable`. No finding, count or gap changes.

| Level "review" from the ruleset | Status |
|---|---|
| Something was checked, flagged or not | `review` |
| Nothing was there to check | `not_applicable` |
| Data was missing | `incomplete` |

## Limits

- **A rule that depends on a policy** has the status `review` also with nothing to evaluate, as before this ticket. `evaluation_summary` says `not_applicable` there.
- Reports from before keep their status. If the rules run again over such a report, a finding of an SES domain stays. The proof of a domain without a finding says "not applicable" there, because the type is missing.
- A domain without any status is unknown now, and was reported before. The collector never saves one: it records a gap.
- Which status SES gives for a domain with an own key (BYODKIM) through the older API is not checked. No page was found, and no live account was scanned.
- X-119 was found here and is open.

## Rollback

Revert the commit. The new field and the status are additions.
