# Ticket 118: an advice that AWS no longer offers, and a check that is only for domains

Start from your own files, as they are now in the product: `given/118/`. Write the results to `out/118/`, with a short `NOTES.md`. File names, `path`, `id_suffix`, `dashboard_name` and `evidence_policy` stay. The [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md) applies; read the AWS pages yourself, and state nothing that no page says.

## 1. `acm-certificate-with-transparency-logging-disabled.json` (X-89)

Only texts and references change. Conditions and `evidence` stay as they are. The level becomes `review`; the ruleset is changed here, not by you.

| Fact | Source |
|---|---|
| The opt-out is no longer available, and the parameter is deprecated | <https://docs.aws.amazon.com/acm/latest/APIReference/API_CertificateOptions.html> |
| `UpdateCertificateOptions` changes only the domain validation method and the export of a certificate. It cannot change the logging preference, so the present remediation does not work | <https://docs.aws.amazon.com/acm/latest/APIReference/API_UpdateCertificateOptions.html> |
| ACM logs all its public certificates except Amazon N2 certificates | <https://docs.aws.amazon.com/acm/latest/userguide/acm-concepts.html> |
| AWS does not say what happens to certificates that were kept out earlier, nor when the opt-out ended, nor what the value is after a renewal | none; do not fill the gap |

The remediation has to be something that a person can do: find out whether this certificate is in the public logs, and what to do if it is not. It must not name a command or setting that no longer exists. The part about host names that must stay private can stay if it is still right. Check whether title and rationale fit a finding that a person decides.

## 2. `ses-identity-dkim-not-verified.json` (X-91)

| | |
|---|---|
| Item | One SES identity. New: only an identity that is a domain |
| Flagged | It is a domain, `DkimEnabled` is true, and `DkimVerificationStatus` is not `Success` |
| Not flagged | It is a single e-mail address, whatever the other fields say, also if they have no value; or signing is off; or the status is `Success` |
| Unknown | A domain with a field that has no value, and no other field decides |

- The field `name` holds the domain or the address, as text. An address has an `@`, a domain never has one. Ask `name` in the conditions, because reports that were saved earlier have no other field for it.
- New reports also have the field `IdentityType`, `Domain` or `EmailAddress`. Use it in `evidence`, in `applies`, so that the proof says "not applicable" for an address. Do not ask it in `conditions`.

| `name` | `DkimEnabled` | `DkimVerificationStatus` | Answer |
|---|---|---|---|
| `example.com` | true | `Pending`, `Failed`, `TemporaryFailure`, `NotStarted` | flagged |
| `example.com` | true | `Success` | not flagged |
| `example.com` | false | `NotStarted` | not flagged |
| `example.com` | true | no value | unknown |
| `alerts@example.com` | true or false | any, or no value | not flagged |

| Fact for the texts | Source |
|---|---|
| The status is only for domain identities. An address inherits DKIM from its domain | <https://docs.aws.amazon.com/ses/latest/APIReference/API_GetIdentityDkimAttributes.html>, <https://docs.aws.amazon.com/ses/latest/dg/send-email-authentication-dkim.html> |
| It can take up to 72 hours until SES finds the records | <https://docs.aws.amazon.com/ses/latest/APIReference/API_IdentityDkimAttributes.html> |
| No page was found that says SES **stops** looking after 72 hours. The present remediation says so; remove it, or name the page | |
| Help with records that are not found, or were removed later | <https://docs.aws.amazon.com/ses/latest/dg/troubleshoot-dkim.html> |

The number of records depends on the way DKIM was set up: Easy DKIM has CNAME records, an own key has a TXT record. Check whether "three CNAME records" is right for every domain.

## 3. Addition: the status `Failed` in the proof of the SES rule

A test with the engine of the product showed it: the type `string` in `evidence.fields` takes the texts `unknown`, `failed`, `denied`, `partial`, `unavailable` and `n/a`, in any case, as "could not be read". `Failed` is a real answer of AWS here, so the proof of such a domain says "unknown" and the finding is incomplete. Please give the permitted values of `DkimVerificationStatus` as a list in `evidence.fields`, the five of the [API](https://docs.aws.amazon.com/ses/latest/APIReference/API_IdentityDkimAttributes.html), instead of the type.

Answers to your questions: (1) checked, a flagged domain in an old report stays a finding; (2) no, `name` need not be there; (3) not checked, no such domain is available; it stays open.
