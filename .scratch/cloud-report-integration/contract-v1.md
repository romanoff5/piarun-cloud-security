# Piarun Cloud Security → Security Report: integration contract v1

Status: implementation baseline for coordinated development; do not change unilaterally.
Both projects must retain byte-identical copies of this contract, schema-v1.json and example-v1.json.
The JSON Schema defines the shape; this document defines semantic and transport requirements.
No runtime dependency or source-code sharing between the products is required.

## Scope and invariants

One UTF-8 JSON file represents one saved scan of one provider account. It is not a scanner results
file, a general inventory, a report snapshot, or the existing generic CSV/JSON import format.
An explicit offline export and an explicit HTTPS submission use the exact same bytes. An authorised
human may alternatively upload the file in Security Report, select an assessment, preview and confirm.
There is no intermediate review queue: accepted imports immediately create ordinary Cloud Security
Draft findings in the selected assessment. No automatic approval, report publication, finalisation,
retest, deletion or overwriting of existing findings. Existing review and report QA remain unchanged.
No automatic upload after a scan, no incoming callback or read API, no API key or browser session
required or accepted on the machine endpoint.

## File semantics

Schema: schema-v1.json (JSON Schema 2020-12); example-v1.json is entirely synthetic.
Reject unknown properties, unsupported versions, duplicate JSON names, invalid UTF-8/BOM, non-finite
numbers, invalid calendar timestamps, excessive nesting and any semantic violation. All fields are
required (nullable fields explicitly say unavailable); strings are plain text, never trusted HTML.
Use UTC RFC 3339 timestamps ending in Z (calendar validation is required even if the schema library treats format as annotation). The scan completion time may be null only if the saved results do not record it. Provider is a stable lowercase provider code, not a title.
Account is the original provider account/subscription/project/cluster identifier as a string.
One stable batch UUIDv4 is assigned per exported file; resending never regenerates it.
scan_id is an opaque stable identifier for the saved scan: use its existing stable ID where available,
otherwise lowercase SHA-256 of the original saved results bytes (not a filename or timestamp).
The sender does not include an assessment ID or organisation, user, workflow or visibility fields.
The server chooses the organisation from the explicitly selected assessment, never the payload.

One finding per rule per scan, aggregating distinct non-excepted flagged resources, not one row per
resource. Preserve exact rule_id, level, title, observed evidence, rule rationale/remediation and
explicit mapping where available. Finding external identity is lowercase SHA-256 of the UTF-8 JSON
array [provider, account_id, rule_id], serialized with no extra whitespace, ensure_ascii=false,
no Unicode normalization. Use exact source text for IDs, no case-folding. The hash is not anonymity.
Reject duplicate rule IDs/external IDs, or repeated (service, region, resource_id) in one finding. Receiver recomputes each external_id; mismatches are invalid. Resource uniqueness is per finding, not across distinct rules.
Account settings use a real stable source setting identifier and region/global; invent no resource ID.
If a flagged item lacks its identifier, treat it as incomplete and count a gap; never fabricate the
asset. The whole finding may be omitted only if no attributable flagged resources remain; track it
in omitted_unattributable_count. Combine observed item-level evidence for the same resource in a
bounded plain-text summary without changing the observation or claiming coverage beyond the evidence.
No silent truncation: if lossless safe mapping is not possible within limits fail export explicitly.

Include only findings with at least one attributable, non-excepted flagged item. A flagged item from
an incomplete finding is still eligible. Keep incomplete status and gap context. A review-level
finding is an informational review candidate, never proof of a vulnerability or a pass. Review with
no flagged item, secure, not applicable, fully excepted and unknown-only findings are not imported as
findings; preserve counts in scan metadata. No exception, unknown or missing evidence can become a
flagged resource. A scan with zero findings is valid; it is not proof of security. complete=false if
any collection/evaluation gap, omitted unattributable item or unknown item exists. gaps list contains
safe identifiers and reason codes (no raw provider exceptions); failed rules and missing identifiers
also receive a gap. excluded counts are non-negative counts of source rule-results (except
unknown_item_count, which counts checked items); each excluded rule belongs to exactly one
category, priority omitted_unattributable, excepted, review_only, unknown_only, secure,
not_applicable. unknown_item_count also includes unknown items in included findings. An included
finding with unknown items or known rule-specific collection/evaluation gaps has source_status
incomplete; flag/review status is retained otherwise as provided by the source. Complete scans
have no gaps, unknown items, unknown-only findings, omitted unattributable items or incomplete
findings. If source cannot attest completeness, set complete=false with a safe gap; never infer it
from absence of exported rows. No count of zero implies that omitted rules passed.

| Source level | Draft initial risk_rating / severity | Interpretation |
|---|---|---|
| danger | High | provisional, not validated business risk |
| warning | Medium | provisional, not validated business risk |
| review | Informational | decision/review candidate, not confirmed adverse impact |

The receiver derives this mapping; no client-supplied risk score, CVSS, approval or fix status.
Keep original source level and finding status in internal provenance. No automatic Critical rating. Source-level review is eligible only when its input contains actual
non-excepted flagged items; otherwise count review_only. A review candidate cannot claim a confirmed vulnerability.
Missing impact, remediation, description, classification or evidence remains absent/null (not
"N/A", not invented, not guessed). Informational uses existing native N/A fix-verification/CVSS policy; other imports
have no invented CVSS vector/score. The integration uses a dedicated draft-creation path instead of
the existing generic importer's required-field/upsert path; finalisation requirements are not relaxed.
Retain resource-specific observed configuration in internal structured source provenance. A scanner
SDK observation is not a CLI command/output transcript: never manufacture either. Actual client
evidence must meet Security Report's existing evidence rules; internal source evidence is not
automatically client-facing. No AI synthesis or external URL retrieval during import/export.
References are explicit source HTTPS URLs, rendered safely as text/links, never fetched by import.

## Limits and confidentiality

Maximum body/file 25 MiB (26,214,400 bytes), 1,000 findings, 10,000 total distinct resource entries
across findings, 10,000 gaps, and 32 object/array nesting levels. Per-field limits in schema apply
in Unicode code points; reject instead of truncating. No gzip, multipart or archive on API. No
automatic chunking or partial acceptance in v1. Export only necessary source data: never raw
inventory, credential material, access/session tokens, passwords, private keys, signed URLs,
secret values, provider exception bodies, account display/customer names or unrelated diagnostics.
Account/resource IDs remain confidential; do not claim anonymisation. Exclude/redact sensitive
values before serialization (including nested, textual and reference data), and fail closed if safe
export is not possible. Server validates and rejects obvious forbidden data without echoing it;
cannot assume detection is exhaustive. Files/receipts private by default, stored under operator
control, not checked in; no public artefacts, stdout dumps or sensitive logs.

## Transport

Endpoint: POST /api/integrations/cloud-security/v1/assessments/{assessment_id}/imports/
on a separately configured HTTPS integration origin. assessment_id is the opaque existing
Security Report assessment identifier (1–48 chars), URL path-segment encoded; no query parameters.
Content-Type: application/json (optionally charset=utf-8); Content-Encoding absent or identity.
Idempotency-Key: exact lower-case batch_id UUID string. Body is the exact exported UTF-8 bytes.
Server computes SHA-256 over these bytes. Disallow missing/mismatched key, redirects and alternate
destination inference. Client validates response type, bounded size, IDs, digest and counts.
Use TLS >=1.2 with normal server certificate chain and hostname verification, explicit trusted CA
when private PKI, mandatory client certificate/key. No insecure mode, implicit proxy, redirect,
cookie, HTTP fallback, ambient browser/cloud credentials, or automatically discovering endpoints.
Dedicated client CA, clientAuth EKU, valid dates and verified chain; key possession is authentication,
not authorisation. Receiver binds verified leaf SHA-256 DER fingerprint to active import-only service
principal; expiry/revocation/disable checked per request including keep-alive. Rotate by temporarily
allowing two fingerprints on the same principal, then revoke old immediately. Never send private key.

Authorise before parsing/request lookup and before committing: principal is allowed the specific
assessment AND explicit (provider, account_id) pair, subject to current assessment writable status,
cloud module and organisation scope. Do not infer customer mapping from account identifier. Unknown
or denied assessment returns same response. Check current policies again within transaction; use
the same locking conventions as existing assessment lifecycle operations. Browser upload authenticates
and authorises using existing staff RBAC plus explicit target and account scope validation. No machine
principal access to browser/UI, generic API, exports or other actions. The integration listener is
off by default. Separate protected upstream path and verified identity propagation; public HTTP or
ordinary application listener must never be able to spoof certificate metadata or reach machine route.

## Persistence, duplicate handling, response

Import is atomic: batch receipt, internal provenance, findings and audit commit together; failures
create no findings. Use DB uniqueness and locks for (assessment_id, batch_id) and (assessment_id,
source namespace, external_id); namespace = piarun.cloud-security.v1. Check authorisation on each
request including replay. For same target and key with same digest return original receipt; different
digest is a 409 (even if different actor). A new batch with existing external identity never updates,
reopens or creates duplicate of any existing finding in the same assessment (any status); count as
existing and retain a bounded new scan observation on the internal batch record for comparison.
New IDs create Draft records immediately, with client_visible/include_in_report/
include_in_executive_summary=false, include_internal_notes=false, no automatic approval. Initial fix-verification status for High/Medium is NOT FIXED (existing convention, not a retest);
Informational is N/A, never NOT FIXED. Don't alter existing flags, severity,
evidence or findings on replay or rescan. Audit records only time, actor/principal ID, target ID,
batch ID, counts, outcome and digest; no payload, certificate/key contents, account/resource values
or exception bodies. Retain batch provenance under assessment's access, retention and purge policies;
keep minimal replay tombstone for active assessment lifetime and never resurrect a deleted finding
on replay. Assessment deletion removes related records as required by existing purge rules.

Successful response JSON (201 first commit, 200 replay), exact same receipt body for replay:
```json
{"contract_version":1,"batch_id":"11111111-1111-4111-8111-111111111111","assessment_id":"asm_synthetic","sha256":"<64 lowercase hex characters>","created":2,"existing":0,"received":2,"scan_complete":false}
```
The SHA placeholder is illustrative. Counts are integers >=0, created+existing=received=number of
finding rows, scan_complete equals scan.complete. No resource identifiers, titles or finding IDs
are returned. All success response keys shown are mandatory and no unspecified keys are allowed.
400 malformed/mismatched key, 403 unauthorised target/source (including nonexistent),
409 altered batch or target no longer writable, 413 too large, 415 unsupported media, 422 invalid
schema/semantics, 429 throttled, 503 temporary unavailability; TLS failure may have no HTTP response.
Application error JSON: {"error":{"code":"invalid_payload","message":"Safe bounded description"}};
use stable codes invalid_request, forbidden, conflict, too_large, unsupported_media, invalid_payload,
rate_limited, unavailable. No exception reflection, row data or secrets. Other infrastructure status
or non-JSON responses are errors, never success. Client timeout/connection loss is ambiguous: retain
file and key, operator may explicitly retry identical bytes to same destination. No blind retries.
Browser file import reuses the same validation, mapping, idempotency and transaction, not machine
authentication; server generates the receipt with the selected target.

## Acceptance and compatibility

Both implementations validate the identical synthetic fixture and a shared negative matrix: wrong
version, unknown key, duplicate name, malformed/oversize text, incorrect hash, unknown gap, duplicate
resource/rule key, mismatch counts/complete, secure/excepted/unknown conversion, absent impact and
classification, altered replay and concurrent duplicate, unsupported transport and target/source
mismatch. Verify offline, with local synthetic PKI/test server only, then coordinated synthetic
end-to-end. Validate independent network and app authorisation including invalid, wrong CA, expired,
revoked and disabled certificates, untrusted forwarded headers and direct upstream attempts, wrong
assessment/account, revoked permissions on replay, redirect and untrusted server.
No production deployment, client data, real cloud access, testing live instances, or weakening of
existing security/architecture/provenance gates. Changes to v1 require coordinated owner approval
and identical artefacts in both repositories; incompatible changes require a new version.
