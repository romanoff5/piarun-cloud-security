# Azure Public independent rule requirements

[Programme charter](../pci-programme/spec.md) · [Control requirements](control-requirements.md) ·
[Isolated collector review](collector-review.md)

The owner accepted the isolated collectors and assigned 20–25, in order, on `ticket-50`. Write only for the already
validated Azure Public typed inventory. The writer may use this document, the control requirements and operation receipts,
the independently authored Azure collector declarations, the Piarun model, rule/engine interfaces and the approved
Microsoft sources in the receipts. The legacy rule crosswalk, previous reports, ScoutSuite, repository history and
other checkouts are reviewer inputs. The writer does not open them. All tests are offline and synthetic.

## Assessment contract

Use the shared `AssessmentEngine` and `Rule` contract, with isolated Azure rule modules and a callable catalogue.
Keep engine, shared rules/operators, legacy Azure, CLI, report paths, packages, exception files and other providers unchanged.
Use original ARM or Graph resource IDs through `ResourceRef` and only selected diagnostic evidence. Record an explicit
unknown outcome or scoped gap for unread, malformed, unsupported or incomplete evidence. A valid observed inapplicability
remains separate from denial. Preserve independently supported insecure observations when another field or page is unread.

Use stable, distinctly named Azure rule IDs for new or changed observations. Historical ID and exception equivalence is
reviewer work. No implicit ID aliases or auto-migration. Keep profile-dependent thresholds explicit and opt-in. The default
catalogue must not infer an organization policy, current TLS defaults, workload authentication, plan entitlement, effective
reachability or an unsupported runtime from missing fields. Do not fetch any data in rules. Add clear English title,
reason, remediation and Microsoft references. Never output access keys, token/credential fields, raw settings, URL query
material or arbitrary tag values in rule evidence.

## Ordered slices

| Ticket | Eligible rules and evidence | Required boundary |
| --- | --- | --- |
| 20 | Scoped Entra Conditional Access exclusions and known privileged roles. Explicitly configured RBAC privileged assignment/role context. NSG configured admission for public remote administration or broad protocols based on source, port range, direction, priority and attachment. Configured VNet flow log evidence when target and retained enabled flag match. | No inference about MFA or effective Entra/ARM permissions. A shadowing deny, missing priority/attachment, unverified service tag, no overlapping range, or incomplete child list must produce the documented safe/unknown distinction. VNet, subnet and NSG flow targets are distinct. Legacy watcher existence is limited to observed watcher configuration. |
| 21 | Compute managed disk encryption and Trusted Launch posture where the collected SKU/profile supports the question. Storage HTTPS/TLS, account and container anonymous access, recovery, and profile-dependent CMK/shared key. Key Vault purge protection, observed public access and authorization mode. | Separate SSE, ADE, host encryption and CMK. Anonymous Blob access is only actionable when both account and container settings permit it. Do not conflate an unavailable account with a disabled setting. No inference about general application compliance. |
| 22 | SQL server/database TDE, verified public firewall coverage, named Entra admin, audit policy and stable threat protection or express assessment settings. | SQL `0.0.0.0` Azure-services rule is a separate observation from a broad address range. Find scope by full ARM IDs and observed hierarchy. Parent server auditing may apply when observed enabled. Retain unknown for expired, denied or unsafe endpoints and distinguish classic/express and server/database evidence. |
| 23 | PostgreSQL and MySQL Flexible Server safe transport, applicable public admission and private mode, encryption and explicit recovery policy. | Use documented current/effective configuration fields where present. Pending restart or missing operative values are unknown where they change the verdict. Distinguish shared Azure-service exceptions from full-IP rules and Flexible from historical Single Server semantics. Unsupported diagnostics remain a scoped gap. |
| 24 | Assessed Defender plan or assessment status at verified scope. Explicit policy for required Activity Log alert families, observed notification target references and any verified legacy log profile evidence. | A disabled plan requires a known eligible/profile-required feature. No learned plan defaults. Stale or denied assessment is unknown. Unavailable diagnostic settings, action group recipient payload or contacts remain unsupported. Destination ID is configuration evidence, not proof of log delivery. |
| 25 | Observed main site/slot HTTPS, explicit Basic Publishing Credentials allow flags, and identity or public access under a declared workload policy. | HTTPS and publishing are distinct. Do not infer platform or SCM TLS, runtime support, authentication, certificates or endpoint configuration where the safe collector does not provide it. Slot identity and exceptions remain scope-specific. |

Use the linked Microsoft baselines and exact retained paths. If a target is ambiguous, unsupported by those fields, or
depends on a dated runtime catalogue that was not approved, preserve the gap and record the precise missing evidence
instead of adding a heuristic. Avoid quote reuse from external guidance. No unsupported or preview APIs are added.

For each active version, cover an observed insecure/review case, an observed secure case, an absent/inapplicable case and
a failed or denied collection case. Assert scope/level, stable item identity, emitted count and evidence, including clauses
that keep a confirmed observation when another dependency is unread. Exercise actual collector-shaped fixture data
through the engine, with strict synthetic inputs and the repo guard. Keep per-slice or per-family files small enough for
the architectural ratchet. Do not skip any failure to turn the gate green.
