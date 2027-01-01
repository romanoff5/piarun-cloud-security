> **Distribution strategy update (2027-01-01):** One independent distribution replaces the former compatibility plan. AWS first; Azure and Kubernetes after acceptance. GCP, Alibaba Cloud, Oracle Cloud and DigitalOcean are deferred, unsupported in the target product. Any legacy CLI entries below describe the transitional checkout only, not a supported target contract.

# User documentation and Wiki plan

Publish product-oriented documentation in English. Maintain versioned Markdown in the main repository as the source of truth;
publish to the GitHub Wiki when enabled and writable. Do not copy upstream expressive documentation. Verify commands against the
current parser, authentication implementation, provider catalogue, permission manifests and tests. Label compatibility and isolated
replacement implementations separately. Distinguish source-verified, offline-tested and live-verified workflows.

| Page | Required content |
|---|---|
| Home / Getting started | Installation, supported platforms, first scan, reports, support matrix and navigation |
| AWS authentication | IAM Identity Center, named profiles, STS AssumeRole, cross-account trust and source permissions, external ID, MFA, temporary credentials, credential_process, workload roles, web identity, legacy keys, identity verification and expiration |
| AWS permissions | Both maintained least-privilege policies, trust versus identity policy, SCP/boundary/session restrictions, preflight limitations, service coverage and sensitive metadata |
| AWS assessment examples | Single account, multiple authorised accounts with separate profiles, regional/service scope, rate limits, output isolation and DNS/CDN options |
| Azure authentication and permissions | Current CLI, service principal, managed identity, supported credential files, tenant/subscription scope; replacement adapter separately; ARM and Graph permissions, consent, gaps and safe metadata |
| Kubernetes authentication and RBAC | kubeconfig, contexts, supported exec credentials and managed clusters; read-only RBAC, API discovery, no secret values in replacement, legacy limitations |
| GCP authentication and permissions | Current user/service account routes, ADC and impersonation only where verified, project/folder/organisation scope, IAM permissions and compatibility limits |
| Alibaba Cloud / Oracle Cloud / DigitalOcean | Separate compatibility pages with verified credential options, minimum permissions or explicitly unverified requirements, alpha limitations |
| CLI reference | Provider-specific flags, defaults, combinations, exit codes, examples and version differences |
| Reports and evidence | HTML, JSON/SQLite, offline replay, exceptions, completeness, exports, comparisons, confidential handling and local server security |
| Troubleshooting | Expired sessions, wrong account, denied calls, throttling, missing evidence, install and rollback |
| Architecture and roadmap | Transition, independent components, artifact acceptance, compatibility and licensing links |

## Delivery order

1. AWS authentication, permissions and first assessment (highest priority).
2. CLI reference, installation, reports and troubleshooting.
3. Azure and Kubernetes, distinguishing current main from isolated replacements.
4. Remaining compatibility providers; documentation only, no deferred provider implementation.
5. Check navigation, links, example syntax, permission provenance and consistency with the installed command interface.
   Publish Wiki pages only when access is confirmed; otherwise retain the versioned documentation and record the publication blocker.

Use synthetic identifiers and placeholders. Never include credentials, real customer details or assessment reports.
Do not invent minimum permissions: derive them from actual API operations and official provider permission references,
record unverified permissions and avoid broad administrator grants. No live cloud access or implementation changes are authorised by this plan.
