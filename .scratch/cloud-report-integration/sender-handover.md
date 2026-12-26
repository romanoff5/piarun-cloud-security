# PCRI-01 — handover of the sender

Date: 2026-12-26. State: implemented, and the [joint test](#joint-test-2026-12-26) with the receiver passed. No real installation is set up yet.
[Specification](spec.md), [contract v1](contract-v1.md), [charter of the PCI programme](../pci-programme/spec.md), [use of the commands](../../docs/security-report-integration.md).

## Files that both sides share

| File | SHA-256 of the bytes with line feeds |
|---|---|
| `contract-v1.md` | `74df70a367f9f622dc0abc08eeba86aad08ec7e3c693f94ae01919d6b7a66833` |
| `schema-v1.json` | `90ba0f408dcedfca7fd4f606a43819ddac0b67d3bad5ebc76782f56fdcb85aae` |
| `example-v1.json` | `fbb78d65b48bfc79bf8f2225bf9eb997f6f8ee2184e7e2b1631b9664f1a0b5fe` |
| `sender-output-v1.json`: bytes that the exporter wrote from synthetic results | `2f3d2c6e4637506a3288a17dbfcf7ecae1b967e0fac660c2f0bf9fb9589ab4bc` |

None of the first three was changed. A test compares the digests, and another one writes the last file again. `.gitattributes` keeps the line ends, because Git on Windows
would change the bytes.

## What the receiver has to expect

These follow from contract v1. They are no changes to it.

1. **HTML in rule texts.** 163 of the shipped rule texts have tags such as `<br>` and `<samp>`. The contract asks for the exact text, so they arrive as they are and must be shown as text.
2. **Gaps with a rule that is not in `findings`**, for example of a rule with unknown items only.
3. **`assessment` as service and `unspecified` as Region** in gaps, if the report means the whole account or names no Region.
4. **A path of the report as `resource_id`**, for example `iam.password_policy.length`, for settings, for parts of a resource and for equal names.
5. **`impact` is always null**, and `classification` has one control in each line.
6. **`[redacted]`** in texts. IDs of AWS access keys are replaced too: they are one half of a credential.
7. The file is one line of JSON with a line feed at its end. The order of names has no meaning.

## How the sender reads the answers

- Success needs 200 or 201, `application/json`, exactly the eight fields, and the right batch, assessment, digest, numbers and completeness.
- A refusal needs one of the statuses 400, 403, 409, 413, 415, 422, 429, 503 **and** a JSON body with a code of the contract. The contract lists codes and statuses, but does not say which belong
  together, so every pair is accepted. The message of the server is not shown.
- Everything else, such as a redirect, another status or HTML, leaves the outcome open (exit code 4). The operator may send the same file again.
- With TLS 1.3 a refused client certificate can look like a broken connection. Then the outcome is open as well, although the server has imported nothing.

## Joint test, 2026-12-26

The sender at `79e5f37b4` with Security Report at `198015d6`, on one computer: its own proxy with client certificates, PostgreSQL, a new certificate authority and synthetic results only.

| Step | Result |
|---|---|
| Upload `sender-output-v1.json` as staff | 5 drafts: 3 High, 1 Medium, 1 Informational. The scan is incomplete. Done with the requests of the upload window, not by hand in the browser |
| Send it, and send it again | 201 with 5 created, then 200 with the first receipt |
| The same findings under a new batch ID | 0 created, 5 existing. No draft changed |
| One byte changed under the same batch ID | 409, exit code 3 |
| Another account, another assessment, a certificate withdrawn in Security Report, a disabled principal | 403, exit code 3 |
| A certificate that is expired or revoked by the authority | **Exit code 4**, although nothing was imported: the proxy answers 400 before the application |
| The answer is lost after the commit | Exit code 4. The same file again: 200 and no second draft |
| 24 of the 25 synthetic accounts | All accepted, 166 drafts. Text, references, risk and resources are the ones that were sent |
| Hostile text in title, description and remediation | Shown as text in the list, the finding, the editor and the workbench. No script ran |
| 60 drafts completed, approved and exported | All are in the DOCX and the PDF, without HTML tags |

The last three rows ran on earlier commits of the repair. Since then the draft shows lists and lines in place of HTML tags; the import record keeps the text that was sent.

The first run accepted only 4 of the 24 accounts. The receiver refused HTML tags, the ARN of a secret, `[redacted]` after the name of a secret, and scans with more unknown rules than unknown items.
The contract allows all of them, so the receiver was repaired and neither the contract nor the sender changed.

**Not tested:** the Google Cloud account, a click through the upload window, another computer or network, and real data.
