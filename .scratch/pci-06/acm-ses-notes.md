# Notes for ticket 118

Written 2026-12-31. Two rules, started from `given/118/`.

## Questions

1. **SES, reports that were saved earlier.** They have no `IdentityType`, and `applies` now asks for it. The condition still decides with `name`. RULE-FORMAT.md does not say what the proof becomes if the field of `applies` is absent. Please check that a flagged domain in an old report stays a finding.
2. **SES, `evidence.fields`.** The condition now asks `name`, but `name` is not among the fields of the proof. The requirement asks only for `applies`, so I did not add it. Should it be there?
3. **SES, own key (BYODKIM).** The page of `GetIdentityDkimAttributes` speaks only of Easy DKIM. I found no page that says which status this older API gives for a domain with an own key. Please check it if you have such a domain.

## ACM, `acm-certificate-with-transparency-logging-disabled` (X-89)

- Changed: `rationale`, `remediation`, `references`. The title stays: it says that an opt-out is recorded, and not that the certificate is missing in the logs.
- The rationale already said most of this. New is that somebody has to look, because the level is now `review`.
- The remediation has three outcomes: the certificate is in the logs; it is an Amazon N2 certificate, which ACM does not log; or it is missing, and a new public certificate takes its place. AWS names a public search service only in general; I name none.
- The step with the serial number is my conclusion. AWS says that the certificate goes into the log and that ACM shows its serial number, but describes no comparison.
- The part about private host names is still right. New is that browsers do not trust a private CA by themselves.
- The texts say nothing about older certificates, the end of the opt-out, or the value after a renewal.
- `API_UpdateCertificateOptions` is in the references because the requirement names it. The remediation does not mention it.

## SES, `ses-identity-dkim-not-verified` (X-91)

- Changed: `description` ("SES Domain With ..."), `rationale`, `remediation`, `references`, `evidence.applies`, `conditions`.
- Conditions: `name` without `@`, `DkimEnabled` is true, the status is not `Success`. The first and third question have the form `["not", [...]]`, because `notContainString` and `notEqual` are met without a value, and the table wants unknown.
- **A domain without a status is now unknown.** In ticket 37 it was insecure. This follows the new table.
- **72 hours: there is a page.** `DkimAttributes` of API version 2 says that SES searches for the records for up to 72 hours, with every way of DKIM. The text says this and no longer "stops", and the page is in the references. For a restart I found only the case of a revoked setup, in `troubleshoot-dkim`, so the text names only this case.
- **"Three CNAME records" is not right for every domain.** Easy DKIM has three, an own key has one TXT record. A replica with Deterministic Easy DKIM uses the records of its parent identity in another Region; the text does not name this case.
- The rationale says "signature of the domain", because SES adds a signature of its own (`amazonses.com`) to the messages.
- **Added later (section 3 of the requirement):** `evidence.fields` lists the five values of `DkimVerificationStatus` from `API_IdentityDkimAttributes` instead of the type `string`, because the engine takes the text `Failed` of a `string` as "could not be read". If AWS adds a sixth value, the condition flags it, but the list does not have it. Questions 1 and 2 are answered there (old reports are checked, `name` is not needed); question 3 stays open.
- Dropped: the sentence about single addresses, SPF, "remove identities that are no longer used" (it does not repair the finding), and two references (`...-dkim-easy`, `...-dmarc`), to stay within the sources of the requirement and two more.

## Checks

- 654 cases for the SES rule in an evaluator of my own, written from RULE-FORMAT.md; no difference. All rows of the table are in it, also with `null` and absent fields, and with and without `IdentityType`. **Not** the engine of the product, and `evidence` was not run.
- ACM: `conditions` and `evidence` are equal to the given ones.
- Every address in the references opens. No six words in a row are the same as in the requirement or in the AWS pages below; five of these pages were read but not compared: `API_CertificateDetail`, `acm-certificate-characteristics`, `gs-acm-delete`, `...-dmarc`, `API_VerifyDomainDkim`.
- Line ends are LF.

## Pages read, 2026-12-31

- ACM: `acm-concepts`, `API_CertificateOptions`, `API_UpdateCertificateOptions`, `API_CertificateDetail`, `acm-amazon-n2-characteristics`, `gs-acm-describe`, `acm-public-certificates`, `acm-bestpractices`, `acm-certificate-characteristics`, `gs-acm-delete`, `gs`.
- SES: `send-email-authentication-dkim`, `...-dkim-easy`, `...-dkim-easy-managing`, `...-dkim-bring-your-own`, `...-dkim-deed`, `...-dmarc`, `troubleshoot-dkim`, `troubleshoot-verification`, `creating-identities`, `API_GetIdentityDkimAttributes`, `API_IdentityDkimAttributes`, `API_VerifyDomainDkim`, and `API_DkimAttributes` of version 2.
