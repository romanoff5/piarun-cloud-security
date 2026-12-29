# KSPM SDK and platform compatibility matrix v1.1

Source verification date 2026-12-29. [PCI-10A.02](issues/02-coverage.md) follows the [programme charter](../pci-programme/spec.md)
requirements for independently specified behavior, compatibility, dependency provenance and reversible integration. Every platform below
is a **test target** or an explicitly unverified case. Package resolution is the only executed SDK compatibility check in this slice.

## SDK and Python

| Decision | Evidence and consequence |
|---|---|
| Recommend `kubernetes==37.0.3` | Official stable release dated 2026-11-18, generated for Kubernetes 1.37. The tagged compatibility table identifies identical API coverage for client 37 and server 1.37 and records partial overlap for adjacent versions. Prefer the SDK's integrated `kubernetes.aio` interface for a run-scoped client in ticket 03, contingent on timeout, cancellation, transport close and credential-load tests. [Tagged release](https://github.com/kubernetes-client/python/releases/tag/v37.0.3), [tagged client documentation](https://github.com/kubernetes-client/python/blob/v37.0.3/README.md), [PyPI release metadata](https://pypi.org/pypi/kubernetes/37.0.3/json). |
| Target Python 3.14 | The SDK declares `>=3.10`. This repository currently declares `>=3.11` and validates Python 3.14. A Windows AMD64 Python 3.14.4 wheel-only dry resolution passed with the repository's `python-dateutil==2.9.0.post0`. Version 37.0.3 requires `python-dateutil>=2.8.2`, which conflicts with the `<2.8.1` dateutil limit in the existing manifests for Python below 3.14. Those environments and other OS/ABI builds remain unverified for KSPM. [SDK package metadata](https://pypi.org/project/kubernetes/37.0.3/), [project runtime](../../pyproject.toml), [compatibility dependencies](../../requirements.txt), [core dependencies](../../requirements-core.txt). |
| Keep the pin independent of AWS-only distribution | The dry resolution covers the SDK and the compatible dateutil pin. Compatibility distribution co-resolution, installed artifacts and AWS-only exclusion still require evidence. Preserve the existing runtime and requirements in this slice. [Architecture](architecture.md), [packaging ticket](issues/14-reporting.md), [AWS gate](../pci-01r/issues/49-aws-gate.md). |

### Dependency licensing and advisories

The SDK declares Apache-2.0. The proposed Windows/Python 3.14.4 candidate graph below uses wheel metadata. Preserve required license and
copyright notices, check bundled files and record applicable obligations before distributing the compatibility artifact. In particular,
carry `certifi`'s MPL-2.0 obligations and confirm the applicable choice for `python-dateutil`'s dual license. The project declares
GPL-2.0-only. Apache publishes a GPLv2 compatibility concern for Apache-2.0 code. Ticket 14 must review the planned distribution and
the treatment of combined and separately distributed components before shipping. The existing dependency declaration and the candidate
resolver result do not establish distribution rights. [SDK license at v37.0.3](https://github.com/kubernetes-client/python/blob/v37.0.3/LICENSE),
[SDK wheel metadata](https://pypi.org/project/kubernetes/37.0.3/), [dateutil package metadata](https://pypi.org/project/python-dateutil/2.9.0.post0/),
[Apache Foundation license compatibility](https://www.apache.org/licenses/GPL-compatibility.html), [project license](../../pyproject.toml).

| Declared license | Resolved distribution and exact version |
|---|---|
| Apache-2.0 | `kubernetes==37.0.3`, `aiosignal==1.4.0`, `frozenlist==1.8.0`, `multidict==7.3.0`, `propcache==0.5.4`, `requests==2.34.2`, `websocket-client==1.9.2`, `yarl==1.25.1` |
| Apache-2.0 and MIT | `aiohttp==3.14.5` |
| MIT | `aiohttp-retry==2.9.1`, `annotated-types==0.9.0`, `attrs==26.1.0`, `charset-normalizer==3.5.3`, `durationpy==0.12`, `pydantic==2.14.4`, `pydantic_core==2.50.5`, `PyYAML==6.0.5`, `six==1.17.0`, `typing-inspection==0.4.5`, `urllib3==2.8.1` |
| BSD-3-Clause | `idna==3.22`, `oauthlib==4.0.1` |
| PSF-2.0 | `aiohappyeyeballs==2.7.1`, `typing_extensions==4.16.0` |
| MPL-2.0 | `certifi==2026.11.20` |
| ISC | `requests-oauthlib==2.0.0` |
| Dual license, verify installed files | `python-dateutil==2.9.0.post0` |

The official SDK security page listed no published repository advisories. An OSV PyPI query matched zero advisories for the exact SDK pin.
A separate OSV batch query matched zero advisories across the 27 distributions in the table on 2026-12-29. Resolver results and databases
are time-bound. Repeat against the final lock and artifacts, including any optional authentication dependencies selected later. Installed
SDK behavior, transport security and credentials were outside the dry resolution. [SDK security page](https://github.com/kubernetes-client/python/security),
[OSV API](https://google.github.io/osv.dev/api/).

## Kubernetes server and API versions

| Server range | Proposed coverage and evidence required |
|---|---|
| 1.37, upstream snapshot 1.37.4 | Primary baseline, matching the SDK generation. Test at an approved patched level with representative vendor build suffixes. Package compatibility is documented. Connection and collection are unverified. |
| 1.36, upstream snapshot 1.36.8 | Adjacent-version candidate for the allowlisted stable APIs, contingent on discovery, generated model and normalization tests on equivalent synthetic response shapes. |
| 1.38, upstream snapshot 1.38.0 | Forward-compatibility target only. The client can lag new fields, default changes or capabilities. Establish the exact API intersection by discovery and tests before advertising support. |
| 1.35 and earlier, or 1.39+ | Outside the initial tested target. Upstream 1.35 entered maintenance on 2026-12-28 and is listed through 2027-02-28. Older managed versions may still have vendor support. Assess server lifecycle from the correct platform policy without equating scanner eligibility with server security. |

Upstream patch versions above are the dated documentation snapshot, not permanent scan thresholds. Runtime support requires versioned
synthetic fixtures for the boundary and the platform under [PCI-10A.12](issues/12-managed.md). [Kubernetes releases](https://kubernetes.io/releases/),
[1.35 lifecycle](https://kubernetes.io/releases/1.35/), [client/server compatibility](https://github.com/kubernetes-client/python/blob/v37.0.3/README.md#compatibility).

- Use only the GA resource endpoints in the [permissions matrix](permissions-v1.md). `networking.k8s.io/v1` owns Ingress and NetworkPolicy.
  `admissionregistration.k8s.io/v1` is the candidate for validating policies/bindings. `core/v1`, `apps/v1`, `batch/v1`,
  `rbac.authorization.k8s.io/v1` and `storage.k8s.io/v1` cover the remaining resource types. Discovery and response evidence determine
  feasibility. There is no automatic beta or removed API fallback. A field that disappears or changes interpretation requires a fixture
  and explicit coverage disposition. [API reference v1.38](https://kubernetes.io/docs/reference/generated/kubernetes-api/v1.38/),
  [API deprecation guide](https://kubernetes.io/docs/reference/using-api/deprecation-guide/).
- Recognize the Service `externalIPs` field as deprecated starting in 1.36 and report it only as observed. Do not equate omission with
  evidence of network exposure or enforcement. Treat Pod-level budget fields and policy profile defaults as versioned inputs to resource
  and PSS decisions. Pin their applicability before declaring a result. [Service deprecation](https://kubernetes.io/blog/2026/05/14/kubernetes-v1-36-deprecation-and-removal-of-service-externalips/),
  [Pod-level resource configuration](https://kubernetes.io/docs/tasks/configure-pod-container/assign-pod-level-resources/),
  [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/).

### Coverage projection compatibility

| Version-sensitive case | Required evidence before claiming coverage |
|---|---|
| Pod and container policies | Verify OS applicability, subject types, Pod/container precedence, field absence and documented defaults across the 1.36/1.37 target fixtures and 1.38 forward fixtures. In particular test structured AppArmor, Seccomp, non-root choices, Windows HostProcess, group defaults and probe/lifecycle host overrides. Unsupported declarations stay unknown when required. An explicit declaration does not prove kernel or admission enforcement. |
| Resources, networking and admission | Test Pod-level resource support separately from per-container requests and limits. Preserve unknown for unavailable network implementation facts, Service external IP behavior and vendor-managed admission. Resolve default/omitted policy fields from the served version and keep policy declarations separate from effective admission or packet behavior. |
| Storage and managed platforms | Verify CSI access mode and backing-type capability when required using the approved PVC/PV projections and synthetic fixtures. A supported mode or a declared reclaim policy does not prove runtime mount isolation, sanitization or cloud recovery. Verify platform-specific evidence and authentication in ticket 12. |

The extended evidence uses the existing 24 read-only grants and creates no new API permission. The [historical disposition](historical-disposition-v1.md)
and [migration requirements](historical-disposition-v1.md#identity-exceptions-and-comparison) define a separate modern baseline. Saved-report,
export and historical CLI interoperability are unverified pending [ticket 14](issues/14-reporting.md). Exception equivalence requires the
engine and report stages plus explicit approval for each translation. The SDK pin and package-resolution evidence above are unchanged.

## Platform and authentication targets

| Scenario | Version and scope target | Authentication compatibility | Responsibility, limitations and source |
|---|---|---|---|
| Self-managed conformant clusters | Patched 1.37 baseline, 1.36 candidate, 1.38 forward verification. Linux first. Windows-specific Pod fields require separate fixtures. | An explicitly selected trusted kubeconfig/context, or an explicit scoped token/client certificate where the cluster supports it. Verify cluster identity and TLS. | Operator owns API-server, etcd, node and CNI configuration. Their internals remain unverified by this API-only scope. [Authentication](https://kubernetes.io/docs/reference/access-authn-authz/authentication/), [node metadata](https://kubernetes.io/docs/concepts/architecture/nodes/). |
| Amazon EKS standard, managed/self-managed EC2 nodes | EKS lists 1.36 and 1.37 under standard support in the dated catalog. Treat account, Region and rollout differences as unverified. | A pre-established scoped credential for the intended Kubernetes identity. EKS kubeconfig commonly uses AWS IAM token generation through exec. Any helper integration requires explicit authorization and mock verification. | AWS owns the managed control plane. Kubernetes RBAC is a partial view of cloud access controls. Load balancers, IAM and control-plane configuration remain outside KSPM. [EKS versions](https://docs.aws.amazon.com/eks/latest/userguide/kubernetes-versions.html), [shared security](https://docs.aws.amazon.com/eks/latest/best-practices/security.html), [EKS kubeconfig](https://docs.aws.amazon.com/eks/latest/userguide/create-kubeconfig.html). |
| EKS Auto Mode or Fargate | Candidate workload/API coverage only on allowed 1.36/1.37 platform builds. Validate hidden node, storage and network observations as separate cases. | Same EKS identity boundary. | AWS manages more of the data plane. Node visibility and CNI/volume capabilities must be established per mode. [EKS data plane options](https://docs.aws.amazon.com/eks/latest/best-practices/data-plane.html), [Auto Mode security](https://docs.aws.amazon.com/eks/latest/best-practices/autosecure.html). |
| Azure AKS Standard | AKS lists 1.36 GA in June and 1.37 GA in October 2026. Its 1.38 planning entry lists GA in February 2027. Validate per region and version. | Explicit credentials accepted by the selected cluster. Managed Microsoft Entra commonly uses the `kubelogin` exec format. Model Entra authentication and the selected authorization mode separately. | Microsoft controls the managed control plane. Azure RBAC where enabled and Azure-managed network/profile settings exceed in-cluster RBAC evidence. [AKS versions](https://learn.microsoft.com/en-us/azure/aks/supported-kubernetes-versions), [support policies](https://learn.microsoft.com/en-us/azure/aks/support-policies), [identity](https://learn.microsoft.com/en-us/azure/aks/concepts-identity), [kubelogin](https://learn.microsoft.com/en-us/azure/aks/kubelogin-authentication). |
| AKS Automatic | Separate capability fixtures required. No equivalence to the Standard mode inferred from its version. | Same explicit identity constraints with the selected Automatic authorization setup. | Provider-managed admission and node defaults may change visibility and behavior. [AKS Automatic](https://learn.microsoft.com/en-us/azure/aks/intro-aks-automatic). |
| GKE Standard | 1.36/1.37 candidate where the channel, location and actual served version qualify. The 1.37 schedule has staged channel availability and 1.38 channel dates extend into 2027. | Explicit Kubernetes API credentials. Standard generated user configurations can require `gke-gcloud-auth-plugin`. Treat any helper as a separately reviewed path. | Google manages the control plane. Customer-managed workloads and Kubernetes policy remain assessable when observable. Cloud IAM, Dataplane and actual control-plane configuration are separate. [GKE release schedule](https://docs.cloud.google.com/kubernetes-engine/docs/release-schedule), [shared responsibility](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/shared-responsibility), [cluster access](https://cloud.google.com/kubernetes-engine/docs/how-to/cluster-access-for-kubectl). |
| GKE Autopilot | Separate capability fixtures on selected supported channel builds. | Same GKE identity boundary. | Google additionally manages node infrastructure. Managed admission and network/storage restrictions can affect the visible evidence and supported operations. [GKE shared responsibility](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/shared-responsibility). |

For all scenarios an explicit cluster identity, trusted CA, hostname verification, scoped credentials, expiration behavior and sanitized
errors are required. No implicit default context, ambient credentials, in-cluster credential fallback, exec plugins, cloud authentication,
or subprocess calls. A configuration that requires an as-yet unapproved helper is unsupported for the initial auth path. Separate negative
fixtures cover untrusted kubeconfig and executable credential plugins, wrong cluster, expired token, TLS failure and credential leakage.
Unverified configurations include arbitrary Kubernetes distributions and API extensions, private endpoints without a permitted route,
provider fleet/proxy workflows, high-availability mixed API servers, and auxiliary authentication plugins. [Kubeconfig trust](https://kubernetes.io/docs/concepts/configuration/organize-cluster-access-kubeconfig/),
[ticket 03](issues/03-auth.md), [ticket 12](issues/12-managed.md).

## Offline validation from PCI-10A.12

Verified on 2026-12-29 with Python 3.14.4 and Kubernetes Python SDK 37.0.3. Every row below ran synthetic Kubernetes 1.36.8
and 1.37.4 responses through the explicit session, discovery, projected list reader and assessment engine. The EKS and GKE
suffixes represent build formats. Vendor patch, region, channel and rollout availability still require verification. The
conditions in the last column were injected independently of each platform name.

| Synthetic mode | Version shape | Observed evidence and limitations exercised |
|---|---|---|
| Self-managed Linux | Upstream versions | Aggregated discovery and GA lists. Observed versions, local RBAC, network, workload, admission and storage declarations. API-server, etcd, node and CNI internals remain unknown. |
| EKS Standard, managed EC2 nodes | `-eks-ab123cd` | Aggregated discovery and projected Node metadata. AWS control-plane settings, EKS access entries and IAM remain outside the Kubernetes evidence. |
| EKS Standard, self-managed EC2 nodes | `-eks-bc234de` | Unaggregated discovery, limited to GA paths. Node version declarations remain observable within the selected cluster. |
| EKS Auto Mode | `-eks-cd345ef` | Denied Node list and unverified CNI direction support. Version observation remains available with an incomplete cluster result. |
| EKS Fargate | `-eks-de456fa` | Empty Node list with visibility unverified, denied PV list and absent NetworkPolicy advertisement. Each leaves the dependent control unknown. |
| AKS Standard | Unsuffixed versions | Kubernetes RBAC and projected objects remain observable. Entra identities and Azure RBAC authorization are outside that evidence. |
| AKS Automatic | Unsuffixed versions | Denied Role list and beta-only admission advertisement. Required admission evidence stays unknown and no beta endpoint is queried. |
| GKE Standard | `-gke.10000` | Aggregated GA discovery and projected Kubernetes declarations. Cloud IAM, Dataplane and control-plane internals remain outside the assessment. |
| GKE Autopilot | `-gke.10001` | Partial Node projection and unverified CNI and per-PV CSI capabilities. Visible NetworkPolicy and PVC/PV declarations cannot establish those capabilities. |

- Separate Linux and Windows decision fixtures cover AppArmor and Seccomp, non-root and primary-group precedence, probe hosts,
  HostProcess and OS applicability across both target minors and the 1.38.0 forward fixture. Pod-level budgets require explicit
  capability and verified version semantics. An explicit container budget supplies independent evidence.
- The pinned SDK decoded synthetic stable PodList fields and pagination metadata across 1.36.8, 1.37.4 and 1.38.0.
  The forward fixture demonstrates that a generated model may discard an unknown field. An external projection must independently
  establish field completeness before a declaration can prove absence. A stable discovery/read intersection also worked in the
  1.35.12 and 1.39.0 boundary fixtures. These versions remain outside the initial target.
- The 1.38 fixture leaves version-dependent AppArmor, probe, Pod-budget substitution, Service `externalIPs` and omitted admission
  failure defaults unknown. It preserves applicable explicit declarations. NetworkPolicy selection, CSI access mode and
  visible admission settings do not establish packet enforcement, runtime volume isolation or effective admission.
- Standard EKS, AKS and GKE kubeconfig exec shapes were rejected before SDK construction. The existing explicit-token,
  trusted-context, inline-client-certificate, TLS and expiry fixtures passed. Provider-issued identity end-to-end,
  private connectivity, actual managed defaults, and real managed or self-managed assessments remain unverified.

Sources checked on 2026-12-29 include the [Kubernetes v1.37 API and discovery guide](https://v1-37.docs.kubernetes.io/docs/concepts/overview/kubernetes-api/),
[Pod Security Standards](https://v1-37.docs.kubernetes.io/docs/concepts/security/pod-security-standards/),
[validating admission policy](https://v1-37.docs.kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/),
[SDK v37.0.3 compatibility](https://github.com/kubernetes-client/python/blob/v37.0.3/README.md#compatibility)
and the official platform links above. The existing 24 read-only grants and separately approved projection boundary still apply.

## CIS edition screening

| Deployment | Edition advertised in the CIS catalog on the verification date |
|---|---|
| Self-managed | Kubernetes 2.1.0 |
| EKS | Amazon EKS 2.1.0, EKS Auto Mode 1.1.0 |
| AKS | Azure AKS 2.1.0, AKS Automatic 1.0.0 |
| GKE | GKE 2.1.0, GKE Autopilot 2.1.0 |

Edition selection follows deployment responsibility. Kubernetes-visible RBAC, workload isolation, network declarations and admission
configuration are candidates for an eventual benchmark cross-reference. Managed control-plane settings, cloud controls and host evidence
need a separately observable owner and source. Google documents this division for GKE. [CIS edition catalog](https://www.cisecurity.org/benchmark/kubernetes),
[GKE CIS applicability](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/cis-benchmarks).

CIS describes its free benchmark PDFs as non-commercial on its public site. This public-repository slice uses edition metadata and
vendor-published applicability guidance, with independently derived control decisions from official Kubernetes sources. It neither embeds
benchmark content nor asserts individual recommendation equivalence or compliance. Exact control-number mappings require the applicable
edition's verified usage rights and independent evidence. [CIS benchmark access](https://www.cisecurity.org/cis-benchmarks),
[CIS non-member terms](https://www.cisecurity.org/terms-of-use-for-non-member-cis-products).
