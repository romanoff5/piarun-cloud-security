# KSPM preliminary read-only permissions v1.1

Verified 2026-12-29 for [PCI-10A.02](issues/02-coverage.md). This matrix implements the [programme charter](../pci-programme/spec.md)
requirements for independently specified, least-privilege collection and actionable evidence. It is the requirements input for
[PCI-10A.05](issues/05-rbac.md) and [PCI-10A.06](issues/06-collection.md). Kubernetes scope and resource names use the v1.38
[API reference](https://kubernetes.io/docs/reference/generated/kubernetes-api/v1.38/), [API concepts](https://kubernetes.io/docs/reference/using-api/api-concepts/)
and [RBAC authorization](https://kubernetes.io/docs/reference/access-authn-authz/rbac/), with version eligibility in the
[compatibility matrix](compatibility-v1.md). `core/v1` denotes the empty RBAC API group and `/api/v1` in HTTP paths.
The [v1.1 coverage matrix](coverage-v1.md) changes evidence projections only. All 24 grants, verbs, endpoints and scopes are preserved.
The [RBAC manifest](rbac/kspm-read-only.yaml) implements these rows. The [ticket 05 binding and request contract](issues/05-rbac.md#accepted-interface)
describes the separate namespace and cluster grants and the runtime operation allowlist.

## Namespaced resources

Each row requires the RBAC verb `list` for the stated resource, using HTTP `GET` on its collection in each explicitly selected namespace.
A Role or a namespaced binding to a reusable ClusterRole can grant this scope. For a full-cluster assessment, enumerate the namespace scope
and verify access to every required namespace. Record partial coverage where grants or discovery are incomplete. A single all-namespaces list
requires separate cluster-wide authorization for the namespaced resource and is unnecessary for the per-namespace implementation.

| ID | API | Resource | Verb | Required evidence fields |
|---|---|---|---|---|
| P01 | `core/v1` | `serviceaccounts` | `list` | Name, namespace, UID and automount setting. Drop credential/data references outside the decision. |
| P04 | `core/v1` | `services` | `list` | Identity, type, requested exposure, NodePorts, source ranges, load balancer class and `externalIPs` where served. |
| P05 | `networking.k8s.io/v1` | `ingresses` | `list` | Identity, class, host, route/default backend, TLS hosts and reference name. |
| P06 | `networking.k8s.io/v1` | `networkpolicies` | `list` | Identity, Pod selectors, policy directions, peers, IP blocks and ports. |
| P07 | `core/v1` | `persistentvolumeclaims` | `list` | Identity, phase, class, bound volume name and declared access modes. Scope sensitivity classification comes from the profile. |
| P08 | `apps/v1` | `deployments` | `list` | Object identity and the workload-template fields in `W` below. |
| P09 | `apps/v1` | `statefulsets` | `list` | Object identity and the workload-template fields in `W` below. |
| P10 | `apps/v1` | `daemonsets` | `list` | Object identity and the workload-template fields in `W` below. |
| P12 | `rbac.authorization.k8s.io/v1` | `roles` | `list` | Identity and policy rules. |
| P13 | `rbac.authorization.k8s.io/v1` | `rolebindings` | `list` | Identity, subject references and `roleRef`. |
| P19 | `batch/v1` | `jobs` | `list` | Object identity and the workload-template fields in `W` below. |
| P20 | `batch/v1` | `cronjobs` | `list` | Object identity and the nested job workload-template fields in `W` below. |
| P22 | `core/v1` | `pods` | `list` | Live Pod equivalents of `W`, the label keys needed for network selection, and the declared controlling owner kind, API version, name, UID and controller flag for exact approval scope. |

`W` denotes P08, P09, P10, P19, P20 and P22. Project only the applicable fields below for enabled controls. Templates and live Pods are
distinct subjects. Standalone ReplicaSet and PodTemplate definitions and arbitrary CRDs are outside v1.1.

| Evidence family | Allowlisted projection |
|---|---|
| Pod and container isolation | Scoped identity, OS, host namespace flags and port/protocol, privilege/HostProcess and escalation flags, numeric runAsUser/runAsGroup and runAsNonRoot, capability adds/drops, structured seccomp/AppArmor type and approved profile identifier, readOnlyRootFilesystem, procMount, sysctl names, SELinux type and relevant override presence, and host override presence/field for probes or lifecycle hooks. |
| Workload identity and sensitive references | ServiceAccount reference, effective automount inputs, token projection presence, verified explicit or automatic origin if available, policy-relevant audience classification/requested duration, Secret reference names and bounded key-selector shape. Never retrieve a token, a Secret object, an arbitrary env value, a probe host value or an annotation payload. |
| Images and resources | Container identity and kind, including the init container's `restartPolicy` to identify a long-lived sidecar, declared registry/repository/digest fields, CPU and memory requests and memory limit indicators supported by the selected container or Pod-level policy. No registry calls. |
| Volume sources | Volume identity and source type, Secret/projected source reference names and bounded key-selector shape, and mount association when needed. Exclude host paths, mounted bytes and CSI driver parameters. |

ID-03 resolves the ServiceAccount in the workload namespace through P01 when required. ID-03 and ID-06 use the observed P21 server
version only for versioned defaults. A projected audience class must be supplied by the approved reader when needed for a decision.
The [filter inside the scanner](issues/32-scanner-filter.md) supplies the declared audience word for word.
Identity list pages marked incomplete keep the page gap and mark their returned role, binding and ServiceAccount evidence incomplete.

NET-03 and NET-05 use P22 Pod evidence and a namespace-specific P06 completion observation. It is emitted only after the existing
policy list completes without a gap. Use P11 Namespace labels when the explicit protection profile selects namespaces by label.
NET-06 may use the existing P21 version observation for field semantics. Partial network and Namespace projections retain their gap
and identify affected records as incomplete. None of these decisions adds a read route or fetches a certificate or Secret object.

AD-02 and AD-04 use existing P14/P15 list completion and P11 Namespace labels as needed. CL-02 and CL-03 use P16 list completion
separately from independently established Node visibility. AD-04 can use P21 to resolve the documented failurePolicy default. List
completion adds typed evidence only after the projected list succeeds without a gap. It adds no requests or permission grants.

For SC-01 the approved reader distinguishes `envFrom` from `secretKeyRef` in the projected `source` field. For SC-03 that reader
supplies `keys` for each direct or projected Secret reference, with an empty list for observed absent or empty items. A missing
classification or list whose meaning cannot be established from the old projection remains unknown. SC-03 checks the P21 version
before interpreting an empty key list. SC-02 uses successful P18 list completion when resolving a default, and SC-06 gets CSI
capability from the explicit profile for the verified PV UID. A partial storage projection retains its gap and marks affected
records as incomplete. These checks add no read routes. The reader excludes raw environment values, Secret objects, driver parameters,
mount paths and mounted data.

## Cluster-scoped resources

Each row requires a ClusterRole grant for the resource and an appropriate cluster-scoped binding for this identity when enabled. Use
their cluster collection endpoint with RBAC `list`. Do not add a resource `get` grant for fields already returned by a paginated list.

| ID | API | Resource | Verb | Required evidence fields |
|---|---|---|---|---|
| P02 | `rbac.authorization.k8s.io/v1` | `clusterroles` | `list` | Identity, policy rules and aggregate selectors/effective rules. |
| P03 | `rbac.authorization.k8s.io/v1` | `clusterrolebindings` | `list` | Identity, subject references and `roleRef`. |
| P11 | `core/v1` | `namespaces` | `list` | Identity, label selectors needed for policy applicability and Pod Security Admission labels. Also resolves scope enumeration when required. |
| P14 | `admissionregistration.k8s.io/v1` | `validatingadmissionpolicies` | `list` | Policy identity, declarative matching, failurePolicy and parameter configuration for the selected policy. Do not retain CEL or messages. |
| P15 | `admissionregistration.k8s.io/v1` | `validatingadmissionpolicybindings` | `list` | Policy references, scope selectors, validation actions and parameter omission handling. |
| P16 | `core/v1` | `nodes` | `list` | Identity and kubelet version. No node proxy or host access. |
| P17 | `core/v1` | `persistentvolumes` | `list` | Identity, class, claim reference, reclaim policy, backing volume type and access modes. Exclude volume contents, local paths, parameters and driver-specific credential data. |
| P18 | `storage.k8s.io/v1` | `storageclasses` | `list` | Identity, approved default indicator and reclaim policy. Driver-specific parameters are outside the projection. |

## Exact non-resource permissions

| ID | Scope | HTTP/RBAC verb | Exact non-resource paths | Required observation |
|---|---|---|---|---|
| P21 | Server | `get` | `/version` | Observed server version for CL-01 and CL-03, and supported default semantics where a control needs them. |
| P23 | Discovery | `get` | `/api`, `/apis` | Discover served group/versions and resources through supported discovery content types. |
| P24 | Discovery fallback | `get` | `/api/v1`, `/apis/apps/v1`, `/apis/batch/v1`, `/apis/rbac.authorization.k8s.io/v1`, `/apis/networking.k8s.io/v1`, `/apis/admissionregistration.k8s.io/v1`, `/apis/storage.k8s.io/v1` | Read discovery for an enabled, exact group/version when top-level discovery is unaggregated or insufficient. Never follow arbitrary discovered APIs. |

Resource collection needs P23 and applicable P24 for negotiation. A version-only observation needs P21. P11 also serves
namespace enumeration for full scope. Denied discovery or
an unreadable portion of required inventory is a collection gap even when another service succeeded. No non-resource wildcard, API-root
wildcard, broad `view` grant or OpenAPI resource introspection is required by these controls.

## Data boundary and forbidden access

Since 2027-01-01 the [filter inside the scanner](issues/32-scanner-filter.md) provides the approved projection, by decision of the owner. A raw list may be in
the memory of the scanner until it is filtered. Nothing below changes for what the scanner keeps, assesses, logs or reports.

- No permissions for Secret objects, token values, credential reviews, Pod logs/exec/attach/port forwarding, proxy subresources, mounted
  content, cloud APIs, mutation, impersonation, or wildcard resources/verbs. Exclude `watch`. Policy rule text describing a permission is
  input evidence for ID-02 and grants no scanner access to the named resource. Metadata-only Secret access is outside this matrix.
- Resource RBAC constrains the object endpoint, not response fields. Ordinary lists may include arbitrary annotations and customer
  literals in workload specifications. The scanner must not persist, log or use those fields. [PCI-10A.06](issues/06-collection.md) must
  show how secret-bearing fields and raw customer content are prevented from reaching the assessment boundary for each enabled operation.
  An API request that would retrieve prohibited material is excluded. If an approved read-side projection cannot provide fields within
  that boundary, leave the operation unavailable and emit a gap/unknown outcome. `PartialObjectMetadata` omits `spec` and can still include
  annotations. It supplies neither a safe arbitrary-field projection nor grounds for falling back to full objects.
- Use only necessary allowlisted fields, with no arbitrary annotation payloads, workload literal values, container commands or raw policy
  expressions. Fetch every allowed page or record the operation and cause of the gap. A positive read must be distinguishable from denial,
  an unsupported required API, malformed data and a truncated or expired continuation. Test both authorized and denied requests in tickets
  05/06 using synthetic authentication and transport rather than live clusters.
