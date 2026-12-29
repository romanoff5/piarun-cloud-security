# PCI-10A.02 historical compatibility disposition v1.0

Decision date 2026-12-29. Input is the [independent historical compatibility inventory](historical-compatibility-inventory.md) at
`bcf4cf857e4d0ee1555a280141e5085314a60db6`. This [PCI-10A.02](issues/02-coverage.md) decision follows the
[programme charter](../pci-programme/spec.md) requirements for independently specified behavior, compatibility, retained Piarun work,
license provenance and rollback. The original reviewer handoff is retained verbatim. This decision used that handoff and independently
specified [modern coverage](coverage-v1.md) as its inputs.

Every row is identified by its exact historical service and rule or definition ID. The 181 rows comprise 174 definitions and seven
additional emitted AKS result identities. There are 162 enabled definition identities plus seven enabled variants, with eight unlisted
definitions, two disabled definitions and two family names without their own enabled result ID. Preserve archived findings, identifiers,
version, scope and exceptions as recorded. The modern baseline uses independently assigned identities, with no cross-generation ID reuse
or automatic exception translation authorized by this decision. Related controls convey objective overlap only.

| Disposition | Records | Treatment in the modern baseline |
|---|---:|---|
| Changed | 50 | Related same-domain objective with materially different policy, applicability or evidence. Use the modern control and verify it independently. |
| Replaced | 41 | Independent control or set of controls replaces a historical objective with different subject granularity or policy. Keep historical and modern identities distinct. |
| Unsupported | 76 | Historical check needs evidence outside approved KSPM collection or a scope/policy not offered in v1.1. Related controls, where indicated, cover only their documented subjects. |
| Retired | 10 | Disabled or unlisted definition has no enabled built-in historical output at the review SHA. Omit from the modern baseline and retain old/custom interpretation. |
| Obsolete | 4 | Legacy technology objective has no direct successor in the supported modern target. Preserve old behavior only through the historical interface. |
| **Total** | **181** | **169 historically enabled result identities accounted for.** |

## Decisions used by the matrix

The rationale and verification columns may refer to a decision below. Each row also inherits the archive-only identity treatment above.
Candidate IDs refer to coverage v1.1. The checks below are later gates, with no claim of historical semantic equivalence by this ticket.

| Rationale | Why the proposed disposition applies | Verification before any compatibility claim |
|---|---|---|
| AppArmor | A structured Pod/container declaration assessment replaces the annotation-era check. | Ticket 07 tests effective structured fields and unavailable evidence. Ticket 14 keeps annotation-era item paths readable. |
| Automount | Evaluate the workload's effective automount and policy, including Pod and ServiceAccount defaults. A standalone ServiceAccount finding is replaced by workload-scoped evaluation. | Tickets 07/08 test inheritance/overrides and explicit projections separately. Ticket 14 verifies old account versus workload subjects. |
| Root filesystem | Use one independent read-only-root policy on supported normalized workloads with an explicit applicability policy. | Ticket 07 tests explicit, omitted and unreadable values. Ticket 14 confirms old container item identity. |
| Escalation | Evaluate the declared no-escalation policy separately from effective user identity and privileged mode. | Ticket 07 verifies field interaction, OS and missing evidence. Ticket 14 verifies historical list item identity. |
| Primary group | Evaluate explicit effective primary GID separately from user ID and supplementary groups. | Ticket 07 checks overrides, omitted and unknown values. Ticket 14 checks old container item mapping. |
| User ID | Use effective non-root and UID declarations under independent PSS/profile semantics, with no assumptions about container image users. | Ticket 07 checks Pod/container precedence, OS and unknown behavior. Ticket 14 checks names and historical subject granularity. |
| Capabilities | Declare the selected modern capability policy by API/profile and container role. | Ticket 07 checks add/drop semantics and versioned policy. Ticket 14 checks old item paths. |
| Host namespaces | One control covers effective PID, IPC and networking host declarations across supported workloads. Historical property-level items remain separate in archives. | Ticket 07 verifies each flag and multi-flag cases. Tickets 13/14 verify property/item granularity before any correspondence. |
| Privileged | The Linux privilege decision is separate from Windows HostProcess and host namespace decisions. | Ticket 07 verifies OS, defaulting and unavailable evidence. Ticket 14 validates historical container item identity. |
| CPU ceiling | No universal CPU-limit control is planned. CPU/memory requests and memory limits express the scoped resource exhaustion policy. | Ticket 07 verifies the new bounds without implying equivalent CPU-cap coverage. Ticket 14 keeps historical CPU findings visible. |
| Combined limits | Modern memory-limit coverage has an independent scope, with no claim about old combined CPU/memory decisions. | Ticket 07 tests memory bounds. Tickets 13/14 treat a changed observation scope as coverage change. |
| Memory limit | Scope the memory decision to supported profile/container and Pod-level semantics. | Ticket 07 verifies defaulting, requests versus limits and sidecar/Pod-level applicability. Ticket 14 verifies item paths. |
| Template scope | Standalone ReplicaSet and PodTemplate definitions are outside approved collection. A related control applies only to covered live Pods or supported template types. | Tickets 05/06 verify the permission boundary. Ticket 14 must preserve historical shapes and coverage gaps without attributing findings to another workload. |
| ConfigMap content | Evaluating potential secrets by inspecting ConfigMap contents would exceed the approved evidence boundary. | Tickets 05/06 verify denied or omitted content access. Ticket 14 preserves old view and reports the coverage gap. |
| Network aggregate | Per-Pod directional selection replaces cluster-level policy presence. | Ticket 09 distinguishes empty, denied and partial policy inventory and CNI applicability. Tickets 13/14 verify scope and comparison. |
| Network allow | Evaluate observed broad ingress or egress rule declarations in the selected profile, with selector and CNI limitations. | Ticket 09 verifies both directions and policy semantics. Tickets 13/14 verify historical nested item identity. |
| RBAC grants | Modern wildcard, sensitive-resource and delegated privilege controls separate the historical grant aggregate. | Ticket 08 verifies role/scope/aggregation. Tickets 13/14 must validate archived and modern item granularity independently. |
| RBAC subjects | Modern administrative and broad-group grants use configured bindings/subjects. | Ticket 08 checks binding scope, approved groups and gaps. Tickets 13/14 verify exact historical relationship identity. |
| RBAC bindings | Modern administrative/wildcard/group controls separate relationship and rule-definition judgments. | Tickets 08/13 distinguish binding from role and preserve partial coverage. Ticket 14 checks ambiguous historical aggregate paths. |
| AWS control plane | EKS configuration is AWS-owned. Kubernetes observation cannot establish it. | Track through the AWS adapter and its own gates. Tickets 12/14 verify no assumption of equivalence or cloud access in KSPM. |
| Azure subscription | Subscription policy, alerting and monitoring decisions belong to Azure. Exact variant spelling matters only for the historical processing of its report/exception. | Track through the Azure adapter. Tickets 12/14 verify profile, variant/family identity and managed permission separation. |
| GCP control plane and nodes | Managed GKE service and node-pool settings belong to GCP. A legacy label or feature name does not establish a current cloud counterpart. | Track through the GCP adapter. Tickets 12/14 verify managed evidence boundaries and preserve historical output. |
| Inactive definition | No enabled built-in identity at the reviewed SHA. The old reader must still recognize saved custom-profile results if present. | Ticket 14 verifies representative custom/disabled cases. Confirm usage before any later removal in ticket 16. |
| Helm 2 | Tiller is a Helm 2 artifact removed by Helm 3. No new Tiller rule is planned. [Helm 3 migration guidance](https://helm.sh/docs/v3/faq/changes_since_helm2/#removal-of-tiller) | Ticket 14 verifies legacy results and comparison handling. |
| PodSecurityPolicy | The API was removed in Kubernetes 1.25. Namespace Pod Security Admission declarations cover a different current objective. [Kubernetes PodSecurityPolicy lifecycle](https://kubernetes.io/docs/concepts/security/pod-security-policy/) | Ticket 10 verifies supported admission evidence independently. Ticket 14 preserves old result identity. |
| Managed Dashboard | The historical GKE Dashboard add-on is deprecated. Current workload posture does not infer a successor from this old add-on configuration. [GKE add-on API](https://docs.cloud.google.com/java/docs/reference/google-cloud-container/latest/com.google.container.v1.AddonsConfigOrBuilder), [Kubernetes Dashboard transition](https://kubernetes.io/blog/2026/06/01/dashboard-to-headlamp/) | Tickets 12/14 preserve historical interpretation and distinguish absent modern coverage from resolution. |

Each row's last column adds the following compatibility and verification requirements to its rationale.

| Identity or verification class | Archive and migration obligation |
|---|---|
| Object | Preserve exact old service/rule/object or setting key. Ticket 14 must prove cluster, namespace, kind and resource-instance identity before any translation. |
| Workload | Preserve old Pod/template context and property. Tickets 13/14 distinguish requested template from admitted Pod and verify descendant and element identity. |
| List item | Preserve old item paths/keys. Tickets 13/14 verify member stability, reorder, duplicates and key collisions. Position alone cannot establish equivalence. |
| Aggregate | Preserve the legacy service/derived subject. Tickets 13/14 demonstrate any split or merge relationship before comparing or mapping an exception. |
| Managed | Keep the cloud provider, account/subscription/project, cluster and version origin attached. Tickets 12/14 verify provider ownership and output namespace; this matrix grants no KSPM cloud access. |
| Variant | Retain exact case-sensitive emitted ID. Ticket 14 verifies scoped matching for each of the seven concrete results. |
| Family | Non-emitted built-in name at the pinned revision. Ticket 14 must prevent family-level matches to individual variants. |
| Custom profile | Retain archive/custom interpretation. Ticket 14 verifies a representative independently provided old artifact before treating the definition as unused. |
| OD-R1–OD-R6 | Apply the [reviewer's individually identified ambiguities](historical-compatibility-inventory.md#individually-identified-rule-ambiguities) in addition to the stated class. Any later translation or equivalence claim requires explicit owner approval and evidence addressing that ambiguity. |

## Identity, exceptions and comparison

- Preserve original reports, exception files, evidence and source references read-only. Retain the report-generation baseline, provider and
  profile context and original keys. Any import or translation produces a distinct output and an auditable relationship back to its source.
- Use the existing historical reader/viewer path until ticket 14 verifies supported old report variants and the equivalent public contract.
  Preserve documented CLI and compatibility entry points where they remain safe and applicable. Flag prior credential/context behavior
  or data handling that crosses the new security boundary for explicit compatibility decisions instead of reproducing it.
- Treat migration as opt-in. Before proposing application, establish one-to-one equivalence for the cluster identity, account and service
  scope, resource kind/namespace/identity and instance where relevant, and the exact field or stable list member. A matching name or path
  alone is insufficient. Reject multiple matches, ambiguous cluster ownership, recreated objects with uncertain identity, positional
  assumptions, recipe/family matches and any mapping that broadens scope. Keep unmatched historical exceptions attached to their source.
- Require verified equivalence for the historical and modern judgments, applicability and evidence as well as subject identity, then
  explicit owner approval for the precise translation. Tickets 13/14 must establish this with synthetic and separately authorized historical
  artifacts. Approval applies only to the reviewed scope and version. Roll back by discarding translated copies and returning to the
  validated prior path with original reports and exceptions.
- Keep modern and historical baselines separate. Missing or changed coverage, missing identity, unverified applicability or an incomplete
  scan cannot imply remediation. Preserve an explicit change-of-coverage or no-longer-assessable classification. A resolved finding
  requires comparable identity and semantics, reassessment with sufficient evidence and an observed changed outcome.
- The [shared Piarun components](historical-compatibility-inventory.md#independently-authored-piarun-functionality-and-provenance) and
  applicable licenses/notices remain part of the compatibility and packaging obligations. Ticket 12 owns managed runtime compatibility,
  tickets 13/14 own finding and report interoperability, and tickets 15/16 own independent review and any controlled switch/retirement.
  Integration into `main` remains gated by [Ticket 49](../pci-01r/issues/49-aws-gate.md). The default switch requires separate owner approval.

## Complete record matrix

| Historical service | Exact historical ID | Built-in state | Disposition | Related modern controls | Rationale | Compatibility and verification |
|---|---|---|---|---|---|---|
| `config_map` | `configmap-unnecessary-secrets` | Enabled | Unsupported | — | ConfigMap content | Object |
| `cron_job` | `cron-job-apparmor-annotation-missing` | Enabled | Replaced | `KSPM-WI-10` | AppArmor | Object |
| `cron_job` | `cron-job-automounted-service-account-token` | Enabled | Changed | `KSPM-ID-03` | Automount | Object |
| `cron_job` | `cron-job-container-ability-to-modify-root-filesystem` | Enabled | Changed | `KSPM-WI-11` | Root filesystem | List item |
| `cron_job` | `cron-job-container-allowing-privilege-escalation` | Enabled | Changed | `KSPM-WI-07` | Escalation | List item |
| `cron_job` | `cron-job-container-running-as-root-group` | Enabled | Changed | `KSPM-WI-12` | Primary group | List item |
| `cron_job` | `cron-job-container-running-as-root-user` | Enabled | Changed | `KSPM-WI-02` | User ID | List item |
| `cron_job` | `cron-job-container-with-overly-permissive-capabilities` | Enabled | Changed | `KSPM-WI-08` | Capabilities | List item |
| `cron_job` | `cron-job-container-with-possible-root-privileges` | Enabled | Replaced | `KSPM-WI-02` | User ID | List item |
| `cron_job` | `cron-job-host-ipc-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `cron_job` | `cron-job-host-network-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `cron_job` | `cron-job-host-pid-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `cron_job` | `cron-job-kubernetes-container-manifest-hardening` | Unlisted | Retired | — | Inactive definition | Custom profile |
| `cron_job` | `cron-job-privileged-container-running` | Enabled | Changed | `KSPM-WI-03` | Privileged | List item |
| `cron_job` | `cron-job-resources-without-defined-cpu-limit` | Enabled | Unsupported | — | CPU ceiling | List item |
| `cron_job` | `cron-job-resources-without-defined-limits` | Enabled | Replaced | `KSPM-WH-04` | Combined limits | List item |
| `cron_job` | `cron-job-resources-without-defined-memory-limit` | Enabled | Changed | `KSPM-WH-04` | Memory limit | List item |
| `daemon_set` | `daemonset-apparmor-annotation-missing` | Enabled | Replaced | `KSPM-WI-10` | AppArmor | Object |
| `daemon_set` | `daemonset-automounted-service-account-token` | Enabled | Changed | `KSPM-ID-03` | Automount | Object |
| `daemon_set` | `daemonset-container-ability-to-modify-root-filesystem` | Enabled | Changed | `KSPM-WI-11` | Root filesystem | List item |
| `daemon_set` | `daemonset-container-allowing-privilege-escalation` | Enabled | Changed | `KSPM-WI-07` | Escalation | List item |
| `daemon_set` | `daemonset-container-running-as-root-group` | Enabled | Changed | `KSPM-WI-12` | Primary group | List item |
| `daemon_set` | `daemonset-container-running-as-root-user` | Enabled | Changed | `KSPM-WI-02` | User ID | List item |
| `daemon_set` | `daemonset-container-with-overly-permissive-capabilities` | Enabled | Changed | `KSPM-WI-08` | Capabilities | List item |
| `daemon_set` | `daemonset-container-with-possible-root-privileges` | Enabled | Replaced | `KSPM-WI-02` | User ID | List item |
| `daemon_set` | `daemonset-host-ipc-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `daemon_set` | `daemonset-host-network-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `daemon_set` | `daemonset-host-pid-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `daemon_set` | `daemonset-kubernetes-container-manifest-hardening` | Unlisted | Retired | — | Inactive definition | Custom profile |
| `daemon_set` | `daemonset-privileged-container-running` | Enabled | Changed | `KSPM-WI-03` | Privileged | List item |
| `daemon_set` | `daemonset-resources-without-defined-cpu-limit` | Enabled | Unsupported | — | CPU ceiling | List item |
| `daemon_set` | `daemonset-resources-without-defined-limits` | Enabled | Replaced | `KSPM-WH-04` | Combined limits | List item |
| `daemon_set` | `daemonset-resources-without-defined-memory-limit` | Enabled | Changed | `KSPM-WH-04` | Memory limit | List item |
| `deployment` | `deployment-apparmor-annotation-missing` | Enabled | Replaced | `KSPM-WI-10` | AppArmor | Object |
| `deployment` | `deployment-automounted-service-account-token` | Enabled | Changed | `KSPM-ID-03` | Automount | Object |
| `deployment` | `deployment-container-ability-to-modify-root-filesystem` | Enabled | Changed | `KSPM-WI-11` | Root filesystem | List item |
| `deployment` | `deployment-container-allowing-privilege-escalation` | Enabled | Changed | `KSPM-WI-07` | Escalation | List item |
| `deployment` | `deployment-container-running-as-root-group` | Enabled | Changed | `KSPM-WI-12` | Primary group | List item |
| `deployment` | `deployment-container-running-as-root-user` | Enabled | Changed | `KSPM-WI-02` | User ID | List item |
| `deployment` | `deployment-container-with-overly-permissive-capabilities` | Enabled | Changed | `KSPM-WI-08` | Capabilities | List item |
| `deployment` | `deployment-container-with-possible-root-privileges` | Enabled | Replaced | `KSPM-WI-02` | User ID | List item |
| `deployment` | `deployment-host-ipc-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `deployment` | `deployment-host-network-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `deployment` | `deployment-host-pid-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `deployment` | `deployment-kubernetes-container-manifest-hardening` | Unlisted | Retired | — | Inactive definition | Custom profile |
| `deployment` | `deployment-privileged-container-running` | Enabled | Changed | `KSPM-WI-03` | Privileged | List item |
| `deployment` | `deployment-resources-without-defined-cpu-limit` | Enabled | Unsupported | — | CPU ceiling | List item |
| `deployment` | `deployment-resources-without-defined-limits` | Enabled | Replaced | `KSPM-WH-04` | Combined limits | List item |
| `deployment` | `deployment-resources-without-defined-memory-limit` | Enabled | Changed | `KSPM-WH-04` | Memory limit | List item |
| `eks` | `eks-insufficient-control-plane-logging` | Enabled | Unsupported | — | AWS control plane | Managed |
| `eks` | `eks-kms-encryption-disabled` | Enabled | Unsupported | — | AWS control plane | Managed |
| `eks` | `eks-publically-accessible-apiserver` | Enabled | Unsupported | — | AWS control plane | Managed, OD-R1 |
| `job` | `job-apparmor-annotation-missing` | Enabled | Replaced | `KSPM-WI-10` | AppArmor | Object |
| `job` | `job-automounted-service-account-token` | Enabled | Changed | `KSPM-ID-03` | Automount | Object |
| `job` | `job-container-ability-to-modify-root-filesystem` | Enabled | Changed | `KSPM-WI-11` | Root filesystem | List item |
| `job` | `job-container-allowing-privilege-escalation` | Enabled | Changed | `KSPM-WI-07` | Escalation | List item |
| `job` | `job-container-running-as-root-group` | Enabled | Changed | `KSPM-WI-12` | Primary group | List item |
| `job` | `job-container-running-as-root-user` | Enabled | Changed | `KSPM-WI-02` | User ID | List item |
| `job` | `job-container-with-overly-permissive-capabilities` | Enabled | Changed | `KSPM-WI-08` | Capabilities | List item |
| `job` | `job-container-with-possible-root-privileges` | Enabled | Replaced | `KSPM-WI-02` | User ID | List item |
| `job` | `job-host-ipc-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `job` | `job-host-network-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `job` | `job-host-pid-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `job` | `job-kubernetes-container-manifest-hardening` | Unlisted | Retired | — | Inactive definition | Custom profile |
| `job` | `job-privileged-container-running` | Enabled | Changed | `KSPM-WI-03` | Privileged | List item |
| `job` | `job-resources-without-defined-cpu-limit` | Enabled | Unsupported | — | CPU ceiling | List item |
| `job` | `job-resources-without-defined-limits` | Enabled | Replaced | `KSPM-WH-04` | Combined limits | List item |
| `job` | `job-resources-without-defined-memory-limit` | Enabled | Changed | `KSPM-WH-04` | Memory limit | List item |
| `kubernetesengine` | `kubernetesengine-basic-authentication-enabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-certificate-authentication-enabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-cluster-alias-ip-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-cluster-application-layer-encryption-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-cluster-binary-authorization-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-cluster-has-no-labels` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-cluster-logging-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-cluster-master-authorized-networks-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-cluster-metadata-server-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-cluster-monitoring-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-cluster-network-policy-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-cluster-pod-security-policy-config-disabled` | Enabled | Obsolete | `KSPM-AD-01`, `KSPM-AD-03` | PodSecurityPolicy | Managed |
| `kubernetesengine` | `kubernetesengine-cluster-private-endpoint-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-cluster-private-google-access-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-cluster-release-channel` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-cluster-shielded-nodes-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-cluster-workload-identity-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-dashboard-enabled` | Enabled | Obsolete | — | Managed Dashboard | Managed |
| `kubernetesengine` | `kubernetesengine-default-service-account-used` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-legacy-abac-enabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-legacy-metadata-endpoints-enabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-node-auto-repair-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-node-auto-upgrade-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-node-container-optimized-os-not-used` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-node-integrity-monitoring-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-node-secure-boot-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-private-nodes-disabled` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `kubernetesengine` | `kubernetesengine-scopes-not-limited` | Enabled | Unsupported | — | GCP control plane and nodes | Managed |
| `loggingmonitoring` | `logging-monitoring-diagnostic-setting-does-not-exist` | Disabled | Retired | — | Inactive definition | Custom profile |
| `loggingmonitoring` | `logging-monitoring-log-alert-not-exist-create-policy-assignment` | Enabled | Unsupported | — | Azure subscription | Managed |
| `loggingmonitoring` | `logging-monitoring-log-alert-not-exist-nsg` | Family | Unsupported | — | Azure subscription | Family, managed, OD-R6 |
| `loggingmonitoring` | `create_update_NSG_exist` | Enabled variant | Unsupported | — | Azure subscription | Variant, managed, OD-R6 |
| `loggingmonitoring` | `delete_NSG_exist` | Enabled variant | Unsupported | — | Azure subscription | Variant, managed, OD-R6 |
| `loggingmonitoring` | `create_update_NSG_rule_exist` | Enabled variant | Unsupported | — | Azure subscription | Variant, managed, OD-R6 |
| `loggingmonitoring` | `delete_NSG_rule_exist` | Enabled variant | Unsupported | — | Azure subscription | Variant, managed, OD-R6 |
| `loggingmonitoring` | `create_delete_firewall_rule_exist` | Enabled variant | Unsupported | — | Azure subscription | Variant, managed, OD-R6 |
| `loggingmonitoring` | `logging-monitoring-log-alert-not-exist-security-solution` | Family | Unsupported | — | Azure subscription | Family, managed, OD-R6 |
| `loggingmonitoring` | `create_update_security_solution_exist` | Enabled variant | Unsupported | — | Azure subscription | Variant, managed, OD-R6 |
| `loggingmonitoring` | `delete_security_solution_exist` | Enabled variant | Unsupported | — | Azure subscription | Variant, managed, OD-R6 |
| `loggingmonitoring` | `logging-monitoring-logging-key-vault-disabled` | Disabled | Retired | — | Inactive definition | Custom profile |
| `loggingmonitoring` | `logging-monitoring-profile-does-not-capture-all-activities` | Enabled | Unsupported | — | Azure subscription | Managed |
| `network_policy` | `networkpolicy-unrestricted-cluster-network-access` | Enabled | Replaced | `KSPM-NET-03`, `KSPM-NET-05` | Network aggregate | Aggregate, OD-R4 |
| `network_policy` | `networkpolicy-unrestricted-cluster-network-egress` | Enabled | Changed | `KSPM-NET-04` | Network allow | List item |
| `network_policy` | `networkpolicy-unrestricted-cluster-network-ingress` | Enabled | Changed | `KSPM-NET-04` | Network allow | Workload |
| `pod` | `pod-apparmor-annotation-missing` | Enabled | Replaced | `KSPM-WI-10` | AppArmor | Object |
| `pod` | `pod-automounted-service-account-token` | Enabled | Changed | `KSPM-ID-03` | Automount | Object |
| `pod` | `pod-container-ability-to-modify-root-filesystem` | Enabled | Changed | `KSPM-WI-11` | Root filesystem | List item |
| `pod` | `pod-container-allowing-privilege-escalation` | Enabled | Changed | `KSPM-WI-07` | Escalation | List item |
| `pod` | `pod-container-running-as-root-group` | Enabled | Changed | `KSPM-WI-12` | Primary group | List item |
| `pod` | `pod-container-running-as-root-user` | Enabled | Changed | `KSPM-WI-02` | User ID | List item |
| `pod` | `pod-container-with-overly-permissive-capabilities` | Enabled | Changed | `KSPM-WI-08` | Capabilities | List item |
| `pod` | `pod-container-with-possible-root-privileges` | Enabled | Replaced | `KSPM-WI-02` | User ID | List item |
| `pod` | `pod-helm-tiller-in-use` | Enabled | Obsolete | — | Helm 2 | Object |
| `pod` | `pod-host-ipc-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `pod` | `pod-host-network-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `pod` | `pod-host-pid-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `pod` | `pod-kubernetes-container-manifest-hardening` | Unlisted | Retired | — | Inactive definition | Custom profile |
| `pod` | `pod-privileged-container-running` | Enabled | Changed | `KSPM-WI-03` | Privileged | List item |
| `pod` | `pod-resources-without-defined-cpu-limit` | Enabled | Unsupported | — | CPU ceiling | List item |
| `pod` | `pod-resources-without-defined-limits` | Enabled | Replaced | `KSPM-WH-04` | Combined limits | List item |
| `pod` | `pod-resources-without-defined-memory-limit` | Enabled | Changed | `KSPM-WH-04` | Memory limit | List item |
| `pod_template` | `podtemplate-apparmor-annotation-missing` | Unlisted | Retired | `KSPM-WI-10` | Inactive definition | Custom profile, OD-R3 |
| `pod_template` | `podtemplate-automounted-service-account-token` | Enabled | Unsupported | `KSPM-ID-03` | Template scope, Automount | Object |
| `pod_template` | `podtemplate-container-ability-to-modify-root-filesystem` | Enabled | Unsupported | `KSPM-WI-11` | Template scope, Root filesystem | List item |
| `pod_template` | `podtemplate-container-allowing-privilege-escalation` | Enabled | Unsupported | `KSPM-WI-07` | Template scope, Escalation | List item |
| `pod_template` | `podtemplate-container-running-as-root-group` | Enabled | Unsupported | `KSPM-WI-12` | Template scope, Primary group | List item |
| `pod_template` | `podtemplate-container-running-as-root-user` | Enabled | Unsupported | `KSPM-WI-02` | Template scope, User ID | List item |
| `pod_template` | `podtemplate-container-with-overly-permissive-capabilities` | Enabled | Unsupported | `KSPM-WI-08` | Template scope, Capabilities | List item |
| `pod_template` | `podtemplate-container-with-possible-root-privileges` | Enabled | Unsupported | `KSPM-WI-02` | Template scope, User ID | List item |
| `pod_template` | `podtemplate-host-ipc-true` | Enabled | Unsupported | `KSPM-WI-01` | Template scope, Host namespaces | Workload |
| `pod_template` | `podtemplate-host-network-true` | Enabled | Unsupported | `KSPM-WI-01` | Template scope, Host namespaces | Workload |
| `pod_template` | `podtemplate-host-pid-true` | Enabled | Unsupported | `KSPM-WI-01` | Template scope, Host namespaces | Workload |
| `pod_template` | `podtemplate-privileged-container-running` | Enabled | Unsupported | `KSPM-WI-03` | Template scope, Privileged | List item |
| `pod_template` | `podtemplate-resources-without-defined-cpu-limit` | Enabled | Unsupported | — | Template scope | List item |
| `pod_template` | `podtemplate-resources-without-defined-limits` | Enabled | Unsupported | `KSPM-WH-04` | Template scope, Combined limits | List item, OD-R2 |
| `pod_template` | `podtemplate-resources-without-defined-memory-limit` | Enabled | Unsupported | `KSPM-WH-04` | Template scope, Memory limit | List item |
| `rbac` | `rbac-dangerous-grants` | Enabled | Replaced | `KSPM-ID-02`, `KSPM-ID-04`, `KSPM-ID-05` | RBAC grants | Aggregate, OD-R5 |
| `rbac` | `rbac-dodgy-subjects` | Enabled | Replaced | `KSPM-ID-01`, `KSPM-ID-07` | RBAC subjects | Aggregate, OD-R5 |
| `rbac` | `rbac-permissive-bindings` | Enabled | Replaced | `KSPM-ID-01`, `KSPM-ID-02`, `KSPM-ID-07` | RBAC bindings | Aggregate, OD-R5 |
| `replica_set` | `replicaset-apparmor-annotation-missing` | Enabled | Unsupported | `KSPM-WI-10` | Template scope, AppArmor | Object |
| `replica_set` | `replicaset-automounted-service-account-token` | Enabled | Unsupported | `KSPM-ID-03` | Template scope, Automount | Object |
| `replica_set` | `replicaset-container-ability-to-modify-root-filesystem` | Enabled | Unsupported | `KSPM-WI-11` | Template scope, Root filesystem | List item |
| `replica_set` | `replicaset-container-allowing-privilege-escalation` | Enabled | Unsupported | `KSPM-WI-07` | Template scope, Escalation | List item |
| `replica_set` | `replicaset-container-running-as-root-group` | Enabled | Unsupported | `KSPM-WI-12` | Template scope, Primary group | List item |
| `replica_set` | `replicaset-container-running-as-root-user` | Enabled | Unsupported | `KSPM-WI-02` | Template scope, User ID | List item |
| `replica_set` | `replicaset-container-with-overly-permissive-capabilities` | Enabled | Unsupported | `KSPM-WI-08` | Template scope, Capabilities | List item |
| `replica_set` | `replicaset-container-with-possible-root-privileges` | Enabled | Unsupported | `KSPM-WI-02` | Template scope, User ID | List item |
| `replica_set` | `replicaset-host-ipc-true` | Enabled | Unsupported | `KSPM-WI-01` | Template scope, Host namespaces | Workload |
| `replica_set` | `replicaset-host-network-true` | Enabled | Unsupported | `KSPM-WI-01` | Template scope, Host namespaces | Workload |
| `replica_set` | `replicaset-host-pid-true` | Enabled | Unsupported | `KSPM-WI-01` | Template scope, Host namespaces | Workload |
| `replica_set` | `replicaset-kubernetes-container-manifest-hardening` | Unlisted | Retired | — | Inactive definition | Custom profile |
| `replica_set` | `replicaset-privileged-container-running` | Enabled | Unsupported | `KSPM-WI-03` | Template scope, Privileged | List item |
| `replica_set` | `replicaset-resources-without-defined-cpu-limit` | Enabled | Unsupported | — | Template scope | List item |
| `replica_set` | `replicaset-resources-without-defined-limits` | Enabled | Unsupported | `KSPM-WH-04` | Template scope, Combined limits | List item |
| `replica_set` | `replicaset-resources-without-defined-memory-limit` | Enabled | Unsupported | `KSPM-WH-04` | Template scope, Memory limit | List item |
| `service` | `service-helm-tiller-in-use` | Enabled | Obsolete | — | Helm 2 | Object |
| `service_account` | `serviceaccount-automounted-service-account-token` | Enabled | Replaced | `KSPM-ID-03` | Automount | Object |
| `stateful_set` | `statefulset-apparmor-annotation-missing` | Enabled | Replaced | `KSPM-WI-10` | AppArmor | Object |
| `stateful_set` | `statefulset-automounted-service-account-token` | Enabled | Changed | `KSPM-ID-03` | Automount | Object |
| `stateful_set` | `statefulset-container-ability-to-modify-root-filesystem` | Enabled | Changed | `KSPM-WI-11` | Root filesystem | List item |
| `stateful_set` | `statefulset-container-allowing-privilege-escalation` | Enabled | Changed | `KSPM-WI-07` | Escalation | List item |
| `stateful_set` | `statefulset-container-running-as-root-group` | Enabled | Changed | `KSPM-WI-12` | Primary group | List item |
| `stateful_set` | `statefulset-container-running-as-root-user` | Enabled | Changed | `KSPM-WI-02` | User ID | List item |
| `stateful_set` | `statefulset-container-with-overly-permissive-capabilities` | Enabled | Changed | `KSPM-WI-08` | Capabilities | List item |
| `stateful_set` | `statefulset-container-with-possible-root-privileges` | Enabled | Replaced | `KSPM-WI-02` | User ID | List item |
| `stateful_set` | `statefulset-host-ipc-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `stateful_set` | `statefulset-host-network-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `stateful_set` | `statefulset-host-pid-true` | Enabled | Replaced | `KSPM-WI-01` | Host namespaces | Workload |
| `stateful_set` | `statefulset-kubernetes-container-manifest-hardening` | Unlisted | Retired | — | Inactive definition | Custom profile |
| `stateful_set` | `statefulset-privileged-container-running` | Enabled | Changed | `KSPM-WI-03` | Privileged | List item |
| `stateful_set` | `statefulset-resources-without-defined-cpu-limit` | Enabled | Unsupported | — | CPU ceiling | List item |
| `stateful_set` | `statefulset-resources-without-defined-limits` | Enabled | Replaced | `KSPM-WH-04` | Combined limits | List item |
| `stateful_set` | `statefulset-resources-without-defined-memory-limit` | Enabled | Changed | `KSPM-WH-04` | Memory limit | List item |
