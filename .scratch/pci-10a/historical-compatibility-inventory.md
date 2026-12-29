# PCI-10A.02 historical compatibility inventory v1.0

| Review record | Value |
| --- | --- |
| Historical product | Piarun Cloud Security compatibility distribution, package version `5.14.0+romanoff5.main`. This is a pinned development snapshot, Git describe `5.14.0-927-gbcf4cf857`, with no tag at the reviewed commit. |
| Reviewed revision | `romanoff5/piarun-cloud-security` at `bcf4cf857e4d0ee1555a280141e5085314a60db6` |
| Reviewer and tool | OpenAI Codex (GPT-6), owner-assigned independent review session, 2026-12-29 |
| Scope | The `kubernetes` provider command, selectable built-in profiles, all tracked Kubernetes finding definitions, and the shared contracts that affect its results. The historical package declares Python 3.11 or later with an unpinned Kubernetes SDK dependency. Review checks used Windows and Python 3.14.4. Cluster and SDK version support is unverified. |
| Source exposure | The reviewer examined historical declarations and implementation where required to confirm external behavior. Functional summaries are independently worded. This handoff is an input to PCI-10A.02. |

## Evidence references

| Ref | Evidence |
| --- | --- |
| C1 | Requirements and handoff boundary. [Programme charter](../pci-programme/spec.md), [PCI-10A](spec.md), [PCI-10A.02](issues/02-coverage.md), [inventory request](historical-inventory-contract.md). |
| C2 | Independent target requirements and candidate control IDs. [Coverage matrix v1.0](coverage-v1.md), [compatibility v1.0](compatibility-v1.md), [architecture](architecture.md). |
| C3 | Shared public file, identity, status and command contracts. [External contracts](../../docs/pci/EXTERNAL-CONTRACTS.md), [report tooling](../../docs/report-tools.md). |
| R1 | Pinned built-in profile and finding inventories. Exact case-sensitive names and service keys cross-checked from the tracked definitions and the shared rule reader. Rows give the historical applicability and evidence level established by static review. |
| R2 | Pinned Kubernetes CLI, collection, report and exception boundaries. Static review of registered interfaces and externally observable shapes. The CLI parser was exercised independently of the scanner. |
| R3 | Pinned shared exception, report-version and comparison behavior. [Verification scope](#verification-scope). |
| P1 | Repository provenance. [Component assessment](../../docs/pci/PCI-01/PCI-01-COMPONENT-ASSESSMENT.md), [provenance governance](../../docs/pci/PROVENANCE-GOVERNANCE.md) and the ledger rows below. |

## Built-in profiles and counts

| Profile | Selection at this SHA | Referenced definitions | Configured entries | Enabled result IDs |
| --- | --- | ---: | ---: | ---: |
| `default` | Unqualified CLI/programmatic default | 129 | 129 | 129 |
| `aks` | Managed AKS CLI selection or named profile | 135 | 140 | 138 |
| `eks` | Managed EKS CLI selection or named profile | 132 | 132 | 132 |
| `gke` | Managed GKE CLI selection or named profile | 157 | 157 | 157 |
| `filters` | Display-filter profile, also selectable by name as an empty finding ruleset | 0 | 0 | 0 |

The four finding profiles all include the same 129 Kubernetes-native IDs. Their union references **166 of 174** definitions. **164** definitions have an enabled entry. Two AKS definitions are disabled, eight definitions are unreferenced, and two enabled AKS definition names produce seven exact parameterized result IDs in place of their own names. The union is **169** selectable enabled `(service, rule ID)` pairs with no collisions within any profile, across **556** enabled profile memberships. The inventory has **181** rows (174 definition names plus seven parameterized IDs). The 12 rows without an enabled result ID are the eight unreferenced names, two disabled names and two AKS family names. Built-in name and `.json` spelling are profile aliases. The seven AKS results are separate identities. No other built-in rule ID aliases, renumbered duplicates, missing definitions or nonempty filter rules were found at this SHA. A user-supplied ruleset can change rule selection or generate other identities. Installed or earlier releases and private rulesets are outside the count.

## CLI and callable contracts

All rows cover the pinned revision. Parser findings are marked R2-tested. Runtime behavior is static evidence unless stated otherwise.

| Record | Surface | Argument, default and observable behavior | Evidence |
| --- | --- | --- | --- |
| CLI-01 | `scout kubernetes`, `python scout.py kubernetes`, legacy `scout --provider kubernetes` | Required provider subcommand, with global `-h/--help` and `-v/--version`; help/version exit 0. Bad syntax exits 2. `--provider` is a compatibility spelling before the subcommand. | C3, R2-tested |
| CLI-02 | `-c/--cluster-provider`, `--subscription-id` | Optional string enum `aks\|eks\|gke`, default unset. Without a choice, use Kubernetes configuration and the default profile unless a ruleset is supplied. With a choice, the CLI selects the matching built-in profile even when an explicit `--ruleset` was supplied. Optional subscription string is accepted only with AKS; omission uses the Azure default. AKS uses Azure CLI authentication, EKS the AWS default credential mode, and GKE GCP user credentials, alongside kubeconfig. | R2-tested for parse and precedence |
| CLI-03 | `--config-file`, `--context`, `--do-not-persist-config` | Optional path and context strings. Defaults use the SDK config location and current context. Persistence is enabled by default; the switch disables it. Cluster mode does not remove the need for a usable kubeconfig. Kubernetes has no separate token, certificate, in-cluster or cloud-profile flag in this CLI. Kubeconfig is the credential-mode boundary. | R2 |
| CLI-04 | `--ruleset [NAME_OR_PATH]`, `--exceptions [PATH]` | Rules default to `default.json`. File paths and built-in names with or without `.json` are accepted; an existing explicitly named path takes precedence over the same built-in name, subject to CLI-02. Bare `--ruleset` follows default resolution. Exceptions default to absent, including a bare flag. Invalid ruleset loading can return 106; exception-read/application failures are logged and can leave prior selection effects in the report. | C3, R1, R2 |
| CLI-05 | `--services NAME [NAME …]`, `--skip NAME [NAME …]`, `--list-services` | Optional service include/exclude lists, default empty (all available in scope, no exclusions). Listing prints available services and exits 0 after provider initialization. Service availability depends on cluster evidence and managed mode. | R2 |
| CLI-06 | `-l/--local`, `--update`, `-f/--force` | Boolean flags default off. Local implies force in the CLI and aborts at provider initialization with 102 for Kubernetes at this SHA (static). The generic update path first collects fresh data, then attempts to carry forward out-of-scope services from an earlier report. Kubernetes update success and scope/identity continuity require a separate check. Force permits overwriting. | C3, R2 |
| CLI-07 | `--report-dir PATH`, `--report-name NAME`, `--timestamp [TEXT]`, `--no-browser` | Optional directory and name default to the standard report directory and provider-derived name. Timestamp is omitted by default; a bare flag uses current UTC and text supplies a suffix. Browser opening defaults on. | C3, R2 |
| CLI-08 | `--result-format json\|sqlite`, `--serve [NAME]`, `--host HOST`, `--port INT` | JSON default; SQLite is an alternate saved format. Serving defaults off. Host defaults to `127.0.0.1` and port to `8000`. The scanner CLI reaches its serve branch after authentication and provider initialization; a separate saved-report reader is available. Kubernetes serve behavior and optional name handling require runtime verification. | C3, R2 |
| CLI-09 | `--max-workers INT`, `--max-rate INT`, `--debug`, `--quiet`, `--logfile [PATH]`, `--strict-completeness` | Defaults are 10 workers, rate unset, debug and quiet off, output file unset and strict mode off. These are shared settings. Kubernetes-wide enforcement of the rate/worker limits was unverified. Strict mode returns 201 when the saved report marks collection incomplete or evidence unevaluated, ahead of the generic logged-error status. | C3, R2 |
| CLI-10 | `ScoutSuite.__main__.run`, `run_async` | Supported sync and awaitable callables return a scan status. `run` requires no active event loop in its thread. Public Kubernetes keyword arguments are `kubernetes_cluster_provider`, `kubernetes_config_file`, `kubernetes_context`, `kubernetes_persist_config` and `kubernetes_azure_subscription_id`, with CLI defaults. Direct callers supply `ruleset` independently; CLI-only validation and managed profile override do not apply. | C3, R2 |
| CLI-11 | Status codes | 0 completed without recorded errors; 101 authentication; 102 provider initialization; 103 report setup; 104 collection or saved input; 105 preprocessing; 106 rule loading/evaluation; 107 display filters; 108 postprocessing; 109 report write; 130 interrupt; 200 finished with logged errors; 201 strict coverage failure. Report-write failure takes priority over completion statuses. A zero exit or finding count alone does not establish a complete cluster assessment. | C3, R2 |
| CLI-12 | `scout-report`, `python -m ScoutSuite.report_tools` | Saved-report `export` (JSONL default, CSV, SARIF or OCSF) and `compare` are offline reader commands. Compare optionally writes JSON; `--fail-on-new` returns 1 for `new` or `first_assessed`. Tool errors return 2. `export-security-report` writes an offline draft and `send-security-report` submits it using the separate shared integration contract. Kubernetes-specific interoperability for that integration is unverified. | C3, R2 |

## Results, identity and historical readers

| Record | Observed contract and migration concern | Evidence |
| --- | --- | --- |
| RES-01 | New results declare integer `report_schema_version: 1`. The historical reader accepts omitted or explicit integer 0 and integer 1, and rejects other versions. `provider_code` is `kubernetes`; `provider_name` is a display label. `account_id` is a string derived from kubeconfig selection. Explicit selection uses the context name; implicit selection uses the cluster name from the current context. Two names for the same cluster can compare as different accounts; the same name can also recur in distinct kubeconfigs. Default report name has a `kubernetes-` prefix plus the historical context-derived name, with colons replaced by hyphens. | C3, R2, R3 |
| RES-02 | `services` is an object keyed by service, `service_list` lists the assessed services, and `metadata` supports display. Native resources are grouped by kind/service and API version, with namespace, name and object evidence where present. Legacy object keys reflect namespace/name rather than Kubernetes UID. Normalized names can collide, and version, namespace or name changes can alter paths. Keep originals and scope as evidence for a later explicit mapping. | R1, R2 |
| RES-03 | `services.SERVICE.findings.RULE` is keyed by exact report ID. `level` is a string, `items` a list of dotted paths, and `flagged_items` and `checked_items` are integers. Optional `item_keys` strings align with flagged items; absent/non-list keys lack the content-identity guarantee. `assessment_status`, `undetermined_items` and `evaluation_summary` carry evaluation/unknown evidence when emitted. Historical absence of these fields does not establish secure evidence. The inventory table describes item granularity. | C3, R1, R2 |
| RES-04 | Native workload items may name an object, Pod specification, positional container or its resource setting. Published native paths can differ from evaluation/exception paths. Counts and visible membership can change for owned Pods and selected controllers. The historical item key arrays and saved paths can diverge after these display changes. Verify path and key alignment in representative historical reports before reusing either. | R1, R2 |
| RES-05 | `last_run` records time, version, profile, parameters and summary. `collection_status` records `success` or `partial`, a completeness boolean, issues and evidence check information. Unknown, denied, unavailable and omitted scope require separate care. Coverage of all historical discovery/collection failures is unverified. Older reports can lack collection status entirely. Shared comparison treats that absence as missing coverage when judging disappearance; shared update can mark earlier data incomplete. | C3, R2, R3 |
| RES-06 | The report includes `NAME.html` with local assets, plus `scoutsuite-results/scoutsuite_results_NAME.js` or its SQLite `.db` counterpart. The JavaScript result is a prefixed JSON object; the tooling also accepts plain JSON. The shared reader supports the historical data-only SQLite encoding. The format label inside results can still be `json` for SQLite. The exceptions companion is `scoutsuite_exceptions_NAME.js` (empty object when unused); `scoutsuite_errors_NAME.json` is optional. Retain the report layout and original bytes for offline opening. | C3, R2 |
| RES-07 | Exports preserve provider/account, service, exact rule ID, resource path and applicable key, with `flagged`, `excepted`, `unknown` or `not_assessed` statuses where available. Resource name, ID, ARN or region may be empty in Kubernetes rows. JSONL includes `resource_key`; SARIF carries the existing `scoutsuiteFinding/v1` fingerprint and `scoutsuiteFinding/v2` when a list key is available. Legacy output and reports may contain confidential evidence and should stay local to their authorized users. | C3, R2 |
| RES-08 | A historical report is a record of what that assessment found. Preserve schema 0/1 reading and the authorized historical viewer/export route. Native schema validation, reader compatibility and successful Kubernetes CLI replay are three separate contracts. Kubernetes viewer render, SQLite round trip, historical report fidelity, parallel writer behavior and draft-system import were unverified. | C3, R2, R3 |

## Exceptions and comparison

| Record | Historical contract and proposed disposition | Evidence |
| --- | --- | --- |
| EX-01 | **Retained** for an equivalent rule and mapped item. Exception input maps service to exact rule ID to a list of item strings. Exception files use the historical JavaScript-header/JSON format; the companion preserves that structure. Matching is scoped to the current report's service and exact, case-sensitive rule ID. An unmatched rule under a known service is skipped. An unknown service can produce a logged failure rather than a silent skip. The entry carries no cluster binding. | C3, R2 |
| EX-02 | **Retained** for an equivalent object identity. A path-only entry matches the exact historical evaluation item path. A path in the saved report may have a different spelling. Native object names are scoped by the legacy report path and can be ambiguous across renamed objects, contexts or normalized keys. Owner decision **OD-02** covers path conversion and ambiguous paths. | C3, R2 |
| EX-03 | **Retained** for a proven keyed item. A string of the form `ITEM PATH k1:…` identifies a list item. When accompanied by a plain entry for the same path, the key controls and the plain path supplies no fallback. For the historical scanner the key resolves within the service and rule, so equal keys can affect more than one matching item. The shared Piarun engine ledger additionally specifies a place constraint; equivalence between the two contracts requires evidence. Owner decision **OD-02**. | C3, R2, R3, P1 |
| EX-04 | **Changed** candidate for positional-only exceptions. An unkeyed list path can hide the item occupying that position after reordering. When a key is available but the path alone matched, `uncertain_exceptions` records this uncertainty. Retain the original exception with its source report; require review before using it with a new inventory. Owner decision **OD-02**. | C3, R2, R3 |
| EX-05 | **Retained** for equivalent outcomes. A matching flagged item moves from `items` to `excepted_items`; `flagged_items` and applicable keys are updated. Applying an exception does not change `checked_items` at that stage. Later Kubernetes report processing can affect counts. Exports and comparisons can distinguish an exception from resolution. Older saved files may have no excepted evidence. Owner decision **OD-03** covers postprocessing and old report differences. | C3, R2, R3 |
| EX-06 | **Changed** candidate for the two AKS families. Exceptions target the seven concrete case-sensitive IDs listed below. A family name neither selects all variants nor serves as a historical emitted alias. Keep variants separate in archived results. Any later change of alert evidence or item granularity requires review of all seven IDs individually. | R1, R2, OD-R |
| EX-07 | **Retained** comparison behavior for equivalent findings. Same provider and account are required. Comparison pairs service, exact rule ID and resource key or path, preserving multiplicity for repeated identities. A matching exception can be `now_excepted`; absence after a verified assessment can be `resolved`; missing rule or coverage can be `no_longer_assessable`. A new row without prior coverage can be `first_assessed`. Other rows are `new`, `changed` or `unchanged`. Scanner version, ruleset and engine differences are warnings. Renames, cluster aliases, collisions and normalized evidence can change comparison without a posture change. | C3, R2, R3, OD-01–03 |

## Rule inventory

Each backticked rule name is the stable record ID for **OD-R**, together with its service key. It names either an exact emitted ID or a definition/family name specifically marked as non-emitted. Scope is the pinned revision throughout. All rows use **R1** for profile, service, level and shape, and **R2**, **RES-03–04** and **EX-01–07** for external behavior. Rule membership and concrete IDs have high confidence. Functional applicability and item granularity are static, with lower confidence for the individually noted ambiguities. No rule decision or candidate mapping was established by cluster execution.

- **Profile and level.** `All` means Default, AKS, EKS and GKE. `A/E/G` means only the named managed profile. `W` is warning; `D` is danger. `Off` means disabled. `Unlisted` means shipped without a built-in selection. `Family` denotes a definition name whose configured outputs are the separately listed variants.
- **Item and exception class.** `O` refers to a named native object or object-level setting, `P` to a Pod/workload or policy specification, `L` to a positional member or nested setting, `S` to a service/aggregate or derived RBAC record, and `M` to managed cloud evidence. `L` requires separate path/key and reorder proof. Any class may need an exact path translation before exceptions can carry over, particularly when aggregate or named identities change. Disabled, unlisted and family rows have no exception match of their own under pinned built-ins. An unlisted or disabled definition may become selectable in a custom profile.
- **Applicability.** Native rules address observed resources of the listed category and applicable historical API shape, not every served API version. Container entries concern container evidence within that workload; associated resource limits, host namespace choices and service-account settings belong to that same workload. AKS cloud findings concern Azure subscription evidence, EKS findings the selected managed control plane, and GKE findings Google Cloud project/cluster or node-pool evidence. Managed profile choice alone proves no such evidence was collected.
- **Outcome.** An enabled rule can flag an item of the listed kind when its historical decision finds the condition of concern. Zero items do not certify a complete assessment. Scope, unknown behavior and item identity must be verified before an exception or cross-generation comparison adopts a modern rule. No historical predicate, threshold, display text or asset is carried by these summaries.
- **Proposed disposition.** `Changed` means a related modern control exists but independent policy, scope, outcome or identity can differ. `Replaced` groups an older check under broader, differently modeled coverage. `Unsupported` means no equivalent control is in the reviewed matrix or the legacy collection crosses the new boundary. `Obsolete` means a historical feature-specific check has no proposed modern successor. `Retired` is proposed only for definitions with no pinned built-in output. These are review proposals, and every row remains individually open under **OD-R**. The IDs in the last column are candidates, never aliases; `—` means no candidate. For every emitted row, keep legacy ID and exceptions with the old report. Historical ID reuse, migration and rule-to-rule comparison require the owner to resolve that row and verify equivalent judgment and item identity. No compatibility action is inferred from a similar name.

| Exact ID / definition | Service | Resource category | Profile / level | Functional purpose | Item | Proposed disposition / candidate |
| --- | --- | --- | --- | --- | --- | --- |
| `configmap-unnecessary-secrets` | `config_map` | ConfigMap | All / W | Flags potentially sensitive material stored in a ConfigMap. | O | Unsupported / — |
| `cron-job-apparmor-annotation-missing` | `cron_job` | CronJob | All / W | Looks for a missing AppArmor profile declaration of the historical annotation form. | O | Unsupported / — |
| `cron-job-automounted-service-account-token` | `cron_job` | CronJob | All / D | Flags workload service-account token automount exposure. | O | Changed / `KSPM-ID-03` |
| `cron-job-container-ability-to-modify-root-filesystem` | `cron_job` | CronJob | All / W | Flags a container root filesystem that may be writable. | L | Unsupported / — |
| `cron-job-container-allowing-privilege-escalation` | `cron_job` | CronJob | All / W | Flags container privilege escalation exposure. | L | Changed / `KSPM-WI-02` |
| `cron-job-container-running-as-root-group` | `cron_job` | CronJob | All / D | Flags root-group use by a container. | L | Unsupported / — |
| `cron-job-container-running-as-root-user` | `cron_job` | CronJob | All / D | Flags root-user use by a container. | L | Changed / `KSPM-WI-02` |
| `cron-job-container-with-overly-permissive-capabilities` | `cron_job` | CronJob | All / W | Flags broad Linux capabilities on a container. | L | Changed / `KSPM-WI-02` |
| `cron-job-container-with-possible-root-privileges` | `cron_job` | CronJob | All / W | Flags container configuration with potential root access. | L | Replaced / `KSPM-WI-02` |
| `cron-job-host-ipc-true` | `cron_job` | CronJob | All / D | Flags use of the host IPC namespace. | P | Changed / `KSPM-WI-01` |
| `cron-job-host-network-true` | `cron_job` | CronJob | All / D | Flags use of the host network namespace. | P | Changed / `KSPM-WI-01` |
| `cron-job-host-pid-true` | `cron_job` | CronJob | All / D | Flags use of the host process namespace. | P | Changed / `KSPM-WI-01` |
| `cron-job-kubernetes-container-manifest-hardening` | `cron_job` | CronJob | Unlisted | Shipped container hardening definition; the built-in profiles do not establish its outcome. | L | Retired / — |
| `cron-job-privileged-container-running` | `cron_job` | CronJob | All / D | Flags privileged container configuration. | L | Changed / `KSPM-WI-01` |
| `cron-job-resources-without-defined-cpu-limit` | `cron_job` | CronJob | All / W | Flags a missing CPU limit for a container. | L | Changed / `KSPM-WH-03` |
| `cron-job-resources-without-defined-limits` | `cron_job` | CronJob | All / W | Flags missing container resource limit configuration. | L | Replaced / `KSPM-WH-03` |
| `cron-job-resources-without-defined-memory-limit` | `cron_job` | CronJob | All / W | Flags a missing memory limit for a container. | L | Changed / `KSPM-WH-03` |
| `daemonset-apparmor-annotation-missing` | `daemon_set` | DaemonSet | All / W | Looks for a missing AppArmor profile declaration of the historical annotation form. | O | Unsupported / — |
| `daemonset-automounted-service-account-token` | `daemon_set` | DaemonSet | All / D | Flags workload service-account token automount exposure. | O | Changed / `KSPM-ID-03` |
| `daemonset-container-ability-to-modify-root-filesystem` | `daemon_set` | DaemonSet | All / W | Flags a container root filesystem that may be writable. | L | Unsupported / — |
| `daemonset-container-allowing-privilege-escalation` | `daemon_set` | DaemonSet | All / W | Flags container privilege escalation exposure. | L | Changed / `KSPM-WI-02` |
| `daemonset-container-running-as-root-group` | `daemon_set` | DaemonSet | All / D | Flags root-group use by a container. | L | Unsupported / — |
| `daemonset-container-running-as-root-user` | `daemon_set` | DaemonSet | All / D | Flags root-user use by a container. | L | Changed / `KSPM-WI-02` |
| `daemonset-container-with-overly-permissive-capabilities` | `daemon_set` | DaemonSet | All / W | Flags broad Linux capabilities on a container. | L | Changed / `KSPM-WI-02` |
| `daemonset-container-with-possible-root-privileges` | `daemon_set` | DaemonSet | All / W | Flags container configuration with potential root access. | L | Replaced / `KSPM-WI-02` |
| `daemonset-host-ipc-true` | `daemon_set` | DaemonSet | All / D | Flags use of the host IPC namespace. | P | Changed / `KSPM-WI-01` |
| `daemonset-host-network-true` | `daemon_set` | DaemonSet | All / D | Flags use of the host network namespace. | P | Changed / `KSPM-WI-01` |
| `daemonset-host-pid-true` | `daemon_set` | DaemonSet | All / D | Flags use of the host process namespace. | P | Changed / `KSPM-WI-01` |
| `daemonset-kubernetes-container-manifest-hardening` | `daemon_set` | DaemonSet | Unlisted | Shipped container hardening definition; the built-in profiles do not establish its outcome. | L | Retired / — |
| `daemonset-privileged-container-running` | `daemon_set` | DaemonSet | All / D | Flags privileged container configuration. | L | Changed / `KSPM-WI-01` |
| `daemonset-resources-without-defined-cpu-limit` | `daemon_set` | DaemonSet | All / W | Flags a missing CPU limit for a container. | L | Changed / `KSPM-WH-03` |
| `daemonset-resources-without-defined-limits` | `daemon_set` | DaemonSet | All / W | Flags missing container resource limit configuration. | L | Replaced / `KSPM-WH-03` |
| `daemonset-resources-without-defined-memory-limit` | `daemon_set` | DaemonSet | All / W | Flags a missing memory limit for a container. | L | Changed / `KSPM-WH-03` |
| `deployment-apparmor-annotation-missing` | `deployment` | Deployment | All / W | Looks for a missing AppArmor profile declaration of the historical annotation form. | O | Unsupported / — |
| `deployment-automounted-service-account-token` | `deployment` | Deployment | All / D | Flags workload service-account token automount exposure. | O | Changed / `KSPM-ID-03` |
| `deployment-container-ability-to-modify-root-filesystem` | `deployment` | Deployment | All / W | Flags a container root filesystem that may be writable. | L | Unsupported / — |
| `deployment-container-allowing-privilege-escalation` | `deployment` | Deployment | All / W | Flags container privilege escalation exposure. | L | Changed / `KSPM-WI-02` |
| `deployment-container-running-as-root-group` | `deployment` | Deployment | All / D | Flags root-group use by a container. | L | Unsupported / — |
| `deployment-container-running-as-root-user` | `deployment` | Deployment | All / D | Flags root-user use by a container. | L | Changed / `KSPM-WI-02` |
| `deployment-container-with-overly-permissive-capabilities` | `deployment` | Deployment | All / W | Flags broad Linux capabilities on a container. | L | Changed / `KSPM-WI-02` |
| `deployment-container-with-possible-root-privileges` | `deployment` | Deployment | All / W | Flags container configuration with potential root access. | L | Replaced / `KSPM-WI-02` |
| `deployment-host-ipc-true` | `deployment` | Deployment | All / D | Flags use of the host IPC namespace. | P | Changed / `KSPM-WI-01` |
| `deployment-host-network-true` | `deployment` | Deployment | All / D | Flags use of the host network namespace. | P | Changed / `KSPM-WI-01` |
| `deployment-host-pid-true` | `deployment` | Deployment | All / D | Flags use of the host process namespace. | P | Changed / `KSPM-WI-01` |
| `deployment-kubernetes-container-manifest-hardening` | `deployment` | Deployment | Unlisted | Shipped container hardening definition; the built-in profiles do not establish its outcome. | L | Retired / — |
| `deployment-privileged-container-running` | `deployment` | Deployment | All / D | Flags privileged container configuration. | L | Changed / `KSPM-WI-01` |
| `deployment-resources-without-defined-cpu-limit` | `deployment` | Deployment | All / W | Flags a missing CPU limit for a container. | L | Changed / `KSPM-WH-03` |
| `deployment-resources-without-defined-limits` | `deployment` | Deployment | All / W | Flags missing container resource limit configuration. | L | Replaced / `KSPM-WH-03` |
| `deployment-resources-without-defined-memory-limit` | `deployment` | Deployment | All / W | Flags a missing memory limit for a container. | L | Changed / `KSPM-WH-03` |
| `eks-insufficient-control-plane-logging` | `eks` | EKS log category | E / D | Flags a control-plane log category with insufficient logging. | M | Unsupported / — |
| `eks-kms-encryption-disabled` | `eks` | EKS cluster settings | E / D | Checks for the managed encryption setting backed by KMS. | M | Unsupported / — |
| `eks-publically-accessible-apiserver` | `eks` | EKS endpoint settings | E / W | Checks public control-plane endpoint exposure. Evidence binding remains unresolved. | M | Unsupported / — |
| `job-apparmor-annotation-missing` | `job` | Job | All / W | Looks for a missing AppArmor profile declaration of the historical annotation form. | O | Unsupported / — |
| `job-automounted-service-account-token` | `job` | Job | All / D | Flags workload service-account token automount exposure. | O | Changed / `KSPM-ID-03` |
| `job-container-ability-to-modify-root-filesystem` | `job` | Job | All / W | Flags a container root filesystem that may be writable. | L | Unsupported / — |
| `job-container-allowing-privilege-escalation` | `job` | Job | All / W | Flags container privilege escalation exposure. | L | Changed / `KSPM-WI-02` |
| `job-container-running-as-root-group` | `job` | Job | All / D | Flags root-group use by a container. | L | Unsupported / — |
| `job-container-running-as-root-user` | `job` | Job | All / D | Flags root-user use by a container. | L | Changed / `KSPM-WI-02` |
| `job-container-with-overly-permissive-capabilities` | `job` | Job | All / W | Flags broad Linux capabilities on a container. | L | Changed / `KSPM-WI-02` |
| `job-container-with-possible-root-privileges` | `job` | Job | All / W | Flags container configuration with potential root access. | L | Replaced / `KSPM-WI-02` |
| `job-host-ipc-true` | `job` | Job | All / D | Flags use of the host IPC namespace. | P | Changed / `KSPM-WI-01` |
| `job-host-network-true` | `job` | Job | All / D | Flags use of the host network namespace. | P | Changed / `KSPM-WI-01` |
| `job-host-pid-true` | `job` | Job | All / D | Flags use of the host process namespace. | P | Changed / `KSPM-WI-01` |
| `job-kubernetes-container-manifest-hardening` | `job` | Job | Unlisted | Shipped container hardening definition; the built-in profiles do not establish its outcome. | L | Retired / — |
| `job-privileged-container-running` | `job` | Job | All / D | Flags privileged container configuration. | L | Changed / `KSPM-WI-01` |
| `job-resources-without-defined-cpu-limit` | `job` | Job | All / W | Flags a missing CPU limit for a container. | L | Changed / `KSPM-WH-03` |
| `job-resources-without-defined-limits` | `job` | Job | All / W | Flags missing container resource limit configuration. | L | Replaced / `KSPM-WH-03` |
| `job-resources-without-defined-memory-limit` | `job` | Job | All / W | Flags a missing memory limit for a container. | L | Changed / `KSPM-WH-03` |
| `kubernetesengine-basic-authentication-enabled` | `kubernetesengine` | GKE cluster | G / W | Flags legacy basic authentication on the cluster. | M | Obsolete / — |
| `kubernetesengine-certificate-authentication-enabled` | `kubernetesengine` | GKE cluster | G / W | Flags the managed cluster's client-certificate authentication setting. | M | Unsupported / — |
| `kubernetesengine-cluster-alias-ip-disabled` | `kubernetesengine` | GKE cluster | G / W | Checks whether the cluster uses alias IP networking. | M | Unsupported / — |
| `kubernetesengine-cluster-application-layer-encryption-disabled` | `kubernetesengine` | GKE cluster | G / W | Checks managed application-layer encryption configuration. | M | Unsupported / — |
| `kubernetesengine-cluster-binary-authorization-disabled` | `kubernetesengine` | GKE cluster | G / W | Checks the managed binary authorization setting. | M | Unsupported / — |
| `kubernetesengine-cluster-has-no-labels` | `kubernetesengine` | GKE cluster | G / W | Flags lack of cluster resource labels. | M | Unsupported / — |
| `kubernetesengine-cluster-logging-disabled` | `kubernetesengine` | GKE cluster | G / W | Checks whether managed cluster logging is enabled. | M | Unsupported / — |
| `kubernetesengine-cluster-master-authorized-networks-disabled` | `kubernetesengine` | GKE cluster | G / W | Checks whether the control plane has authorized networks configured. | M | Unsupported / — |
| `kubernetesengine-cluster-metadata-server-disabled` | `kubernetesengine` | GKE cluster | G / W | Checks the managed cluster metadata server configuration. | M | Unsupported / — |
| `kubernetesengine-cluster-monitoring-disabled` | `kubernetesengine` | GKE cluster | G / W | Checks whether managed monitoring is enabled. | M | Unsupported / — |
| `kubernetesengine-cluster-network-policy-disabled` | `kubernetesengine` | GKE cluster | G / W | Checks the managed network policy feature setting. | M | Unsupported / — |
| `kubernetesengine-cluster-pod-security-policy-config-disabled` | `kubernetesengine` | GKE cluster | G / W | Checks the historical managed PodSecurityPolicy setting. | M | Obsolete / — |
| `kubernetesengine-cluster-private-endpoint-disabled` | `kubernetesengine` | GKE cluster | G / W | Checks for a private control-plane endpoint setting. | M | Unsupported / — |
| `kubernetesengine-cluster-private-google-access-disabled` | `kubernetesengine` | GKE cluster | G / W | Checks access to Google services from private nodes. | M | Unsupported / — |
| `kubernetesengine-cluster-release-channel` | `kubernetesengine` | GKE cluster | G / W | Checks cluster release-channel enrollment. | M | Unsupported / — |
| `kubernetesengine-cluster-shielded-nodes-disabled` | `kubernetesengine` | GKE cluster | G / W | Checks whether Shielded Nodes are enabled. | M | Unsupported / — |
| `kubernetesengine-cluster-workload-identity-disabled` | `kubernetesengine` | GKE cluster | G / W | Checks the managed workload identity feature setting. | M | Unsupported / — |
| `kubernetesengine-dashboard-enabled` | `kubernetesengine` | GKE cluster | G / W | Flags the historical managed Kubernetes Dashboard add-on. | M | Obsolete / — |
| `kubernetesengine-default-service-account-used` | `kubernetesengine` | GKE cluster | G / W | Flags use of a default cloud service account for nodes. | M | Unsupported / — |
| `kubernetesengine-legacy-abac-enabled` | `kubernetesengine` | GKE cluster | G / W | Flags legacy attribute-based authorization configuration. | M | Obsolete / — |
| `kubernetesengine-legacy-metadata-endpoints-enabled` | `kubernetesengine` | GKE node pool | G / W | Flags legacy metadata endpoint exposure. | M | Obsolete / — |
| `kubernetesengine-node-auto-repair-disabled` | `kubernetesengine` | GKE node pool | G / W | Checks node automatic repair configuration. | M | Unsupported / — |
| `kubernetesengine-node-auto-upgrade-disabled` | `kubernetesengine` | GKE node pool | G / W | Checks node automatic upgrade configuration. | M | Unsupported / — |
| `kubernetesengine-node-container-optimized-os-not-used` | `kubernetesengine` | GKE node pool | G / W | Checks the configured node operating-system image family. | M | Unsupported / — |
| `kubernetesengine-node-integrity-monitoring-disabled` | `kubernetesengine` | GKE node pool | G / W | Checks node integrity monitoring configuration. | M | Unsupported / — |
| `kubernetesengine-node-secure-boot-disabled` | `kubernetesengine` | GKE node pool | G / W | Checks node Secure Boot configuration. | M | Unsupported / — |
| `kubernetesengine-private-nodes-disabled` | `kubernetesengine` | GKE cluster | G / W | Checks whether the managed cluster uses private nodes. | M | Unsupported / — |
| `kubernetesengine-scopes-not-limited` | `kubernetesengine` | GKE cluster | G / W | Flags broad OAuth access scopes associated with nodes. | M | Unsupported / — |
| `logging-monitoring-diagnostic-setting-does-not-exist` | `loggingmonitoring` | Azure subscription diagnostics | A / Off | Shipped check for missing diagnostic settings. | M | Retired / — |
| `logging-monitoring-log-alert-not-exist-create-policy-assignment` | `loggingmonitoring` | Azure activity-log alert | A / W | Checks alert coverage for policy-assignment creation. | M | Unsupported / — |
| `logging-monitoring-log-alert-not-exist-nsg` | `loggingmonitoring` | Azure activity-log alert family | A / Family | Groups network and firewall alert coverage variants. | M | Unsupported / — |
| `create_update_NSG_exist` | `loggingmonitoring` | Azure activity-log alert | A / W | Checks alert coverage for network security group creation or updates. | M | Unsupported / — |
| `delete_NSG_exist` | `loggingmonitoring` | Azure activity-log alert | A / W | Checks alert coverage for network security group deletion. | M | Unsupported / — |
| `create_update_NSG_rule_exist` | `loggingmonitoring` | Azure activity-log alert | A / W | Checks alert coverage for network security rule creation or updates. | M | Unsupported / — |
| `delete_NSG_rule_exist` | `loggingmonitoring` | Azure activity-log alert | A / W | Checks alert coverage for network security rule deletion. | M | Unsupported / — |
| `create_delete_firewall_rule_exist` | `loggingmonitoring` | Azure activity-log alert | A / W | Checks alert coverage for changes to SQL Server firewall rules. | M | Unsupported / — |
| `logging-monitoring-log-alert-not-exist-security-solution` | `loggingmonitoring` | Azure activity-log alert family | A / Family | Groups security solution alert coverage variants. | M | Unsupported / — |
| `create_update_security_solution_exist` | `loggingmonitoring` | Azure activity-log alert | A / W | Checks alert coverage for security solution creation or updates. | M | Unsupported / — |
| `delete_security_solution_exist` | `loggingmonitoring` | Azure activity-log alert | A / W | Checks alert coverage for security solution deletion. | M | Unsupported / — |
| `logging-monitoring-logging-key-vault-disabled` | `loggingmonitoring` | Azure Key Vault diagnostics | A / Off | Shipped check for Key Vault logging configuration. | M | Retired / — |
| `logging-monitoring-profile-does-not-capture-all-activities` | `loggingmonitoring` | Azure activity-log profile | A / W | Checks coverage of subscription activities in the logging profile. | M | Unsupported / — |
| `networkpolicy-unrestricted-cluster-network-access` | `network_policy` | NetworkPolicy coverage | All / D | Looks for missing network isolation at cluster level. | S | Replaced / `KSPM-NET-03` |
| `networkpolicy-unrestricted-cluster-network-egress` | `network_policy` | NetworkPolicy egress | All / D | Flags broadly allowed outbound network policy entries. | L | Changed / `KSPM-NET-04` |
| `networkpolicy-unrestricted-cluster-network-ingress` | `network_policy` | NetworkPolicy ingress | All / D | Flags broadly allowed inbound network policy configuration. | P | Changed / `KSPM-NET-04` |
| `pod-apparmor-annotation-missing` | `pod` | Pod | All / W | Looks for a missing AppArmor profile declaration of the historical annotation form. | O | Unsupported / — |
| `pod-automounted-service-account-token` | `pod` | Pod | All / D | Flags workload service-account token automount exposure. | O | Changed / `KSPM-ID-03` |
| `pod-container-ability-to-modify-root-filesystem` | `pod` | Pod | All / W | Flags a container root filesystem that may be writable. | L | Unsupported / — |
| `pod-container-allowing-privilege-escalation` | `pod` | Pod | All / W | Flags container privilege escalation exposure. | L | Changed / `KSPM-WI-02` |
| `pod-container-running-as-root-group` | `pod` | Pod | All / D | Flags root-group use by a container. | L | Unsupported / — |
| `pod-container-running-as-root-user` | `pod` | Pod | All / D | Flags root-user use by a container. | L | Changed / `KSPM-WI-02` |
| `pod-container-with-overly-permissive-capabilities` | `pod` | Pod | All / W | Flags broad Linux capabilities on a container. | L | Changed / `KSPM-WI-02` |
| `pod-container-with-possible-root-privileges` | `pod` | Pod | All / W | Flags container configuration with potential root access. | L | Replaced / `KSPM-WI-02` |
| `pod-helm-tiller-in-use` | `pod` | Pod | All / D | Looks for the historical Helm server component. | O | Obsolete / — |
| `pod-host-ipc-true` | `pod` | Pod | All / D | Flags use of the host IPC namespace. | P | Changed / `KSPM-WI-01` |
| `pod-host-network-true` | `pod` | Pod | All / D | Flags use of the host network namespace. | P | Changed / `KSPM-WI-01` |
| `pod-host-pid-true` | `pod` | Pod | All / D | Flags use of the host process namespace. | P | Changed / `KSPM-WI-01` |
| `pod-kubernetes-container-manifest-hardening` | `pod` | Pod | Unlisted | Shipped container hardening definition; the built-in profiles do not establish its outcome. | L | Retired / — |
| `pod-privileged-container-running` | `pod` | Pod | All / D | Flags privileged container configuration. | L | Changed / `KSPM-WI-01` |
| `pod-resources-without-defined-cpu-limit` | `pod` | Pod | All / W | Flags a missing CPU limit for a container. | L | Changed / `KSPM-WH-03` |
| `pod-resources-without-defined-limits` | `pod` | Pod | All / W | Flags missing container resource limit configuration. | L | Replaced / `KSPM-WH-03` |
| `pod-resources-without-defined-memory-limit` | `pod` | Pod | All / W | Flags a missing memory limit for a container. | L | Changed / `KSPM-WH-03` |
| `podtemplate-apparmor-annotation-missing` | `pod_template` | PodTemplate | Unlisted | Looks for a missing AppArmor profile declaration of the historical annotation form. Historical evidence binding is unresolved. | O | Retired / — |
| `podtemplate-automounted-service-account-token` | `pod_template` | PodTemplate | All / D | Flags workload service-account token automount exposure. | O | Changed / `KSPM-ID-03` |
| `podtemplate-container-ability-to-modify-root-filesystem` | `pod_template` | PodTemplate | All / W | Flags a container root filesystem that may be writable. | L | Unsupported / — |
| `podtemplate-container-allowing-privilege-escalation` | `pod_template` | PodTemplate | All / W | Flags container privilege escalation exposure. | L | Changed / `KSPM-WI-02` |
| `podtemplate-container-running-as-root-group` | `pod_template` | PodTemplate | All / D | Flags root-group use by a container. | L | Unsupported / — |
| `podtemplate-container-running-as-root-user` | `pod_template` | PodTemplate | All / D | Flags root-user use by a container. | L | Changed / `KSPM-WI-02` |
| `podtemplate-container-with-overly-permissive-capabilities` | `pod_template` | PodTemplate | All / W | Flags broad Linux capabilities on a container. | L | Changed / `KSPM-WI-02` |
| `podtemplate-container-with-possible-root-privileges` | `pod_template` | PodTemplate | All / W | Flags container configuration with potential root access. | L | Replaced / `KSPM-WI-02` |
| `podtemplate-host-ipc-true` | `pod_template` | PodTemplate | All / D | Flags use of the host IPC namespace. | P | Changed / `KSPM-WI-01` |
| `podtemplate-host-network-true` | `pod_template` | PodTemplate | All / D | Flags use of the host network namespace. | P | Changed / `KSPM-WI-01` |
| `podtemplate-host-pid-true` | `pod_template` | PodTemplate | All / D | Flags use of the host process namespace. | P | Changed / `KSPM-WI-01` |
| `podtemplate-privileged-container-running` | `pod_template` | PodTemplate | All / D | Flags privileged container configuration. | L | Changed / `KSPM-WI-01` |
| `podtemplate-resources-without-defined-cpu-limit` | `pod_template` | PodTemplate | All / W | Flags a missing CPU limit for a container. | L | Changed / `KSPM-WH-03` |
| `podtemplate-resources-without-defined-limits` | `pod_template` | PodTemplate | All / W | Flags missing container resource limit configuration. Historical evidence binding is unresolved. | L | Replaced / `KSPM-WH-03` |
| `podtemplate-resources-without-defined-memory-limit` | `pod_template` | PodTemplate | All / W | Flags a missing memory limit for a container. | L | Changed / `KSPM-WH-03` |
| `rbac-dangerous-grants` | `rbac` | RBAC grant | All / W | Flags grants that confer high-impact permissions. | S | Changed / `KSPM-ID-02` |
| `rbac-dodgy-subjects` | `rbac` | RBAC subject | All / W | Flags subjects associated with broad or concerning access. | S | Changed / `KSPM-ID-01`, `KSPM-ID-02` |
| `rbac-permissive-bindings` | `rbac` | RBAC binding | All / W | Flags bindings with broad access implications. | S | Changed / `KSPM-ID-01`, `KSPM-ID-02` |
| `replicaset-apparmor-annotation-missing` | `replica_set` | ReplicaSet | All / W | Looks for a missing AppArmor profile declaration of the historical annotation form. | O | Unsupported / — |
| `replicaset-automounted-service-account-token` | `replica_set` | ReplicaSet | All / D | Flags workload service-account token automount exposure. | O | Changed / `KSPM-ID-03` |
| `replicaset-container-ability-to-modify-root-filesystem` | `replica_set` | ReplicaSet | All / W | Flags a container root filesystem that may be writable. | L | Unsupported / — |
| `replicaset-container-allowing-privilege-escalation` | `replica_set` | ReplicaSet | All / W | Flags container privilege escalation exposure. | L | Changed / `KSPM-WI-02` |
| `replicaset-container-running-as-root-group` | `replica_set` | ReplicaSet | All / D | Flags root-group use by a container. | L | Unsupported / — |
| `replicaset-container-running-as-root-user` | `replica_set` | ReplicaSet | All / D | Flags root-user use by a container. | L | Changed / `KSPM-WI-02` |
| `replicaset-container-with-overly-permissive-capabilities` | `replica_set` | ReplicaSet | All / W | Flags broad Linux capabilities on a container. | L | Changed / `KSPM-WI-02` |
| `replicaset-container-with-possible-root-privileges` | `replica_set` | ReplicaSet | All / W | Flags container configuration with potential root access. | L | Replaced / `KSPM-WI-02` |
| `replicaset-host-ipc-true` | `replica_set` | ReplicaSet | All / D | Flags use of the host IPC namespace. | P | Changed / `KSPM-WI-01` |
| `replicaset-host-network-true` | `replica_set` | ReplicaSet | All / D | Flags use of the host network namespace. | P | Changed / `KSPM-WI-01` |
| `replicaset-host-pid-true` | `replica_set` | ReplicaSet | All / D | Flags use of the host process namespace. | P | Changed / `KSPM-WI-01` |
| `replicaset-kubernetes-container-manifest-hardening` | `replica_set` | ReplicaSet | Unlisted | Shipped container hardening definition; the built-in profiles do not establish its outcome. | L | Retired / — |
| `replicaset-privileged-container-running` | `replica_set` | ReplicaSet | All / D | Flags privileged container configuration. | L | Changed / `KSPM-WI-01` |
| `replicaset-resources-without-defined-cpu-limit` | `replica_set` | ReplicaSet | All / W | Flags a missing CPU limit for a container. | L | Changed / `KSPM-WH-03` |
| `replicaset-resources-without-defined-limits` | `replica_set` | ReplicaSet | All / W | Flags missing container resource limit configuration. | L | Replaced / `KSPM-WH-03` |
| `replicaset-resources-without-defined-memory-limit` | `replica_set` | ReplicaSet | All / W | Flags a missing memory limit for a container. | L | Changed / `KSPM-WH-03` |
| `service-helm-tiller-in-use` | `service` | Service | All / D | Looks for a Service for the historical Helm server component. | O | Obsolete / — |
| `serviceaccount-automounted-service-account-token` | `service_account` | ServiceAccount | All / D | Flags API token automount at the service-account level. | O | Changed / `KSPM-ID-03` |
| `statefulset-apparmor-annotation-missing` | `stateful_set` | StatefulSet | All / W | Looks for a missing AppArmor profile declaration of the historical annotation form. | O | Unsupported / — |
| `statefulset-automounted-service-account-token` | `stateful_set` | StatefulSet | All / D | Flags workload service-account token automount exposure. | O | Changed / `KSPM-ID-03` |
| `statefulset-container-ability-to-modify-root-filesystem` | `stateful_set` | StatefulSet | All / W | Flags a container root filesystem that may be writable. | L | Unsupported / — |
| `statefulset-container-allowing-privilege-escalation` | `stateful_set` | StatefulSet | All / W | Flags container privilege escalation exposure. | L | Changed / `KSPM-WI-02` |
| `statefulset-container-running-as-root-group` | `stateful_set` | StatefulSet | All / D | Flags root-group use by a container. | L | Unsupported / — |
| `statefulset-container-running-as-root-user` | `stateful_set` | StatefulSet | All / D | Flags root-user use by a container. | L | Changed / `KSPM-WI-02` |
| `statefulset-container-with-overly-permissive-capabilities` | `stateful_set` | StatefulSet | All / W | Flags broad Linux capabilities on a container. | L | Changed / `KSPM-WI-02` |
| `statefulset-container-with-possible-root-privileges` | `stateful_set` | StatefulSet | All / W | Flags container configuration with potential root access. | L | Replaced / `KSPM-WI-02` |
| `statefulset-host-ipc-true` | `stateful_set` | StatefulSet | All / D | Flags use of the host IPC namespace. | P | Changed / `KSPM-WI-01` |
| `statefulset-host-network-true` | `stateful_set` | StatefulSet | All / D | Flags use of the host network namespace. | P | Changed / `KSPM-WI-01` |
| `statefulset-host-pid-true` | `stateful_set` | StatefulSet | All / D | Flags use of the host process namespace. | P | Changed / `KSPM-WI-01` |
| `statefulset-kubernetes-container-manifest-hardening` | `stateful_set` | StatefulSet | Unlisted | Shipped container hardening definition; the built-in profiles do not establish its outcome. | L | Retired / — |
| `statefulset-privileged-container-running` | `stateful_set` | StatefulSet | All / D | Flags privileged container configuration. | L | Changed / `KSPM-WI-01` |
| `statefulset-resources-without-defined-cpu-limit` | `stateful_set` | StatefulSet | All / W | Flags a missing CPU limit for a container. | L | Changed / `KSPM-WH-03` |
| `statefulset-resources-without-defined-limits` | `stateful_set` | StatefulSet | All / W | Flags missing container resource limit configuration. | L | Replaced / `KSPM-WH-03` |
| `statefulset-resources-without-defined-memory-limit` | `stateful_set` | StatefulSet | All / W | Flags a missing memory limit for a container. | L | Changed / `KSPM-WH-03` |

### Individually identified rule ambiguities

| Decision | Affected record | Owner decision and compatibility impact |
| --- | --- | --- |
| OD-R1 | `eks-publically-accessible-apiserver` | Preserve the historical spelling. Static evidence leaves the configured predicate's report subject unconfirmed. Verify against a sanitized saved EKS result before mapping; an endpoint-behavior change must carry a new identity. |
| OD-R2 | `podtemplate-resources-without-defined-limits` | The historical evidence location differs from the adjacent PodTemplate container-limit checks. Establish whether the rule ever produced the expected item in normal historical reports before translating its exceptions. |
| OD-R3 | `podtemplate-apparmor-annotation-missing` | The definition is unlisted and names a different API grouping than the enabled PodTemplate family. Determine whether a user profile ever emitted it before assigning an old exception or comparison route. |
| OD-R4 | `networkpolicy-unrestricted-cluster-network-access` | Cluster-level result identity cannot by itself identify modern protected Pods or demonstrate enforcement. Establish missing versus empty versus denied policy collection before considering any translation. |
| OD-R5 | `rbac-dangerous-grants`, `rbac-dodgy-subjects`, `rbac-permissive-bindings` | Decide each of the three separately. Grant, subject and binding aggregates can split or merge under a modern evidence model. Keep the corresponding saved exceptions dormant until the affected relationship is known. |
| OD-R6 | `logging-monitoring-log-alert-not-exist-nsg`, `logging-monitoring-log-alert-not-exist-security-solution` | Confirm concrete variants against representative historical results when available. Resolve cloud-scope ownership for each of the seven variant rows, including the firewall alert, which belongs to the first family at this revision. A family-level exception would exceed the historical meaning. |

## Other externally observable capabilities

| Record | Historical surface and scope | Proposed disposition and effect | Evidence |
| --- | --- | --- | --- |
| CAP-01 | Kubernetes API discovery and cluster-context collection, including namespaced and cluster-scoped resources, API/server version reporting and grouped inventory. Historical coverage could vary with discoverability and permissions. | **Changed**. Preserve explicit cluster selection. Compare each resource family and report gap on its own evidence. A reported version is inventory evidence; no version-policy rule appears in the historical union. Candidate KSPM-CL-01/02 are modern requirements. | R1, R2; CLI-02/03/05, RES-01/02/05; OD-01/04 |
| CAP-02 | Pod, controller and PodTemplate coverage plus workload image inventory, with live Pods and controller-owned resources represented differently in findings. Regular, init and ephemeral container evidence may contribute where supported by the historical shape. | **Changed**. Workload item and parent/child identity need proof before comparing or migrating exceptions. Inventory of image references does not establish a historical image policy rule. KSPM-WH-01/02 are modern requirements. | R1, R2; RES-03/04, EX-02–04; OD-02/03 |
| CAP-03 | RBAC inventory and relationship summaries for namespaced and cluster roles/bindings, plus service-account/token findings. Native NetworkPolicy inventory and findings concern declared policy configuration. | **Changed**. Candidate KSPM-ID-01–03 and KSPM-NET-03/04 use modern subjects and outcomes. Historical aggregate items require owner review; runtime policy enforcement and per-cluster feature coverage are unverified. | R1, R2; EX-02–07; OD-R, OD-03 |
| CAP-04 | Managed mode adds EKS control-plane evidence, Azure subscription monitoring evidence or GKE project/cluster/node-pool evidence. Managed cloud data can have a wider boundary than the selected Kubernetes context. | **Unsupported** in the current core replacement coverage where cloud APIs are needed. Confirm historical cluster-to-cloud binding, permissions and coverage before any separate managed compatibility decision. Save old managed reports and exact exceptions for the authorized legacy reader. | C1, C2, R1, R2; CLI-02, RES-01/07, EX-06; OD-04 |
| CAP-05 | Historical inventory can expose object configuration or serialized evidence beyond the new scope, including operations on Secret objects with output redaction. Scope and redaction completeness are unverified. | **Unsupported** for legacy data breadth. Access to sensitive object data creates confidentiality risk even when the report masks fields. Preserve approved historical files under existing access controls. Validate that modern evidence stays within the approved read-only, non-secret contract and records gaps. | C1, R2; RES-02/05–08; OD-04 |
| CAP-06 | Saved HTML viewer, JavaScript/SQLite results, report export, exceptions and comparison. | **Retained** for reader compatibility and equivalent item identity. Kubernetes CLI local replay and report serving have separate startup behavior. Old reports and fingerprints remain useful with their original report/version context. | C3, R2, R3; CLI-06/08/12, RES-06–08, EX-07; OD-03/05 |
| CAP-07 | The historical finding union has no dedicated IDs for modern Service exposure approval, Ingress TLS, namespace admission, validating admission binding, image policy, Secret references, storage lifecycle, or version/skew policy. Historical inventory may contain related objects. | **Unsupported** as historical rule mappings; assess the corresponding modern controls independently. A newly covered condition should start its own baseline. | C2, R1; EX-07; OD-R |

## Independently authored Piarun functionality and provenance

The ledger assigns responsibility for the shared components to the repository owner and identifies assisted authorship and source exposure. Entries below support retention review. They do not certify legal independence, provenance of the historical Kubernetes provider, or Kubernetes end-to-end conformance.

| Record | Component and retention evidence | Status and limits |
| --- | --- | --- |
| IND-01 | Typed inventory, placements, collection gaps, findings and outcomes. [Model ledger](../../docs/pci/ledger/pci03-model.json), [architecture](architecture.md). | Independently developed shared model recorded. Reuse subject to the existing contracts. Historical Kubernetes path and scope migration remain open. |
| IND-02 | Assessment Engine and normalized ruleset reading, including persisted exact rule IDs and user exception semantics. [Engine ledger](../../docs/pci/ledger/pci04-engine.json), [declared-rule ledger](../../docs/pci/ledger/pci04-declared-rules.json). | Shared independent work is recorded with observed-output exposure and generic synthetic evidence. The review loaded historical declarations through the shared reader; this confers no independent authorship on those definitions. Historical exception scope requires EX-03 verification. |
| IND-03 | Shared schema 1 mapping, JavaScript/SQLite reading and saved evidence metadata. [Schema ledger](../../docs/pci/ledger/pci03-schema-1.json), [external contracts](../../docs/pci/EXTERNAL-CONTRACTS.md). | Shared work is recorded with observed-output exposure. Schema/identity reuse is a candidate for retention. Reader, normalized model and old viewer compatibility are separate. |
| IND-04 | Run context for limits, gap reporting and lifecycle. [Run-context ledger](../../docs/pci/ledger/pci05-run-context.json). | Shared Piarun work, with adaptation at the historical boundary. Kubernetes-specific limit/lifecycle guarantees and responsibility for old paths remain unverified. |
| IND-05 | Historical Kubernetes provider, kubeconfig/managed auth, declarations, Kubernetes viewer material and compatibility bridge. [Component assessment](../../docs/pci/PCI-01/PCI-01-COMPONENT-ASSESSMENT.md), [bridge ledger](../../docs/pci/ledger/pci04-bridge.json). | Historical/inherited or mixed. No independent Kubernetes-specific adapter, rule corpus or viewer component with applicable retention evidence was identified in the pinned Piarun tree. The bridge ledger records inherited-source exposure separately from shared independent modules. Provenance for individual fork changes or adjacent cloud-provider functionality requires its own records. |
| IND-06 | PCI-10A design and test evidence for the independent target. [Architecture](architecture.md), [coverage matrix](coverage-v1.md), [managed validation ticket](issues/12-managed.md), [reporting ticket](issues/14-reporting.md). | Planning evidence for the target. It does not settle historical mappings or prove a running Kubernetes implementation at the pinned revision. |

## Owner decisions, migration and rollback

| Decision | Required evidence and action |
| --- | --- |
| OD-R | Resolve each inventory record by exact service and ID. Record the approved disposition, modern coverage ID if applicable, and independently verified equivalence for judgment, applicability, item scope, exceptions and comparison. A changed or unresolved contract keeps its historical identity in archived reports, with a separate modern baseline. Review disabled/unlisted records for custom usage before retiring them. |
| OD-01 | Establish a stable cluster identity and a verified mapping from historical explicit and implicit names, scoped to approved kubeconfigs and cloud tenants. Preserve original IDs. Stop an ambiguous comparison rather than silently joining reports from different clusters. |
| OD-02 | Validate namespace, kind, version and item mapping, including name collisions, recreation, reordering and equal list items. Dry-run exception translation on copies. Review unmatched, multiple-match and positional-only entries. Preserve original text and source report reference. |
| OD-03 | Validate a representative authorized old report matrix with schema 0/1, managed/native cases, watch for old status omissions, exception/count differences, dropped owned observations and the effect on exports. Compare old/new side by side and keep the baseline generation visible to downstream consumers. |
| OD-04 | Confirm supported Kubernetes versions, account/cloud binding, RBAC, context selection and safe failure behavior before managed or broader scope is advertised. Treat unavailable approved evidence as unknown or not applicable according to the independently specified contract. Historical collection breadth supplies no permissions grant. |
| OD-05 | Before any later default switch, preserve read access to original reports and exceptions, the previous authorized viewer/reader and an owner-approved rollback route. File changes and exception translation should be reversible and side by side. Roll back by selecting the validated prior reader or prior approved assessment route and reopening the original files. Keep the AWS independence gate, historical notice obligations and any retirement decision in their governing tickets. |

Main compatibility risks are silent exception drift, misleading comparison when a rule or service falls out of scope, cluster/tenant identity collisions, and overclaiming results when evidence is unavailable. Preserve the provenance of each finding and exception, surface unresolved matches, and keep independently assessed evidence separate from old comparison baselines until the owner approves migration.

## Verification scope

- **R1 — completeness.** Compared the exact tracked Kubernetes rule-definition names and profile references at the reviewed SHA with decoded profile entries. Checked membership, enabled flags, levels, duplicate identities, missing and unreferenced definitions. Loaded all five profiles with the shared rule reader in an isolated Python 3.14.4 process and an explicit file allowlist. It reported no loading problems. The runtime rule outcome, resource collection and viewer were outside this check.
- **R2 — CLI parse.** Exercised just the argument parser on Windows/Python 3.14.4 with dummy arguments. Confirmed defaults, the legacy provider spelling, aliases, managed ruleset precedence, CLI local/force coupling, and parser rejection of an unknown managed choice or a subscription outside AKS. No argument was handed to an assessment, report server, credential loader or SDK.
- **R3 — report behavior.** In-memory, synthetic checks of the isolated shared compatibility functions verified schema 0/1 acceptance and rejection of schema 2, list reordering, keyed versus positional exceptions and comparison classification as `unchanged`, `now_excepted`, `no_longer_assessable` or `resolved` for their respective scenarios. No original assessment data or report files were used. This confirms shared unit behavior, with Kubernetes field/path interoperability still open.
- **Handoff validation.** Verified Markdown links locally, matched all rule rows against independent static definition enumeration and the pinned rule-reader output, checked table consistency and artifact scope, and checked that HEAD remained detached at the reviewed SHA.
- **Limits.** Offline Windows review, no installed wheel or SDK version verified, and no scanner invocation, credentials, clusters, cloud APIs, CI, report server, live data, or end-to-end Kubernetes fixtures. Cases for denied/partial reads, missing API versions, workload membership, old reports and managed authentication require qualified follow-up. Inventory totals describe historical exposure only.
