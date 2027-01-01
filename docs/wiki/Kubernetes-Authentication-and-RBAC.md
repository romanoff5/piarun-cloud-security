# Kubernetes authentication and RBAC

[Home](Home.md) | [CLI reference](CLI-Reference.md)

## Choose the implementation

The command `scout kubernetes` uses the compatibility adapter. The independent replacement (PCI-10A) is a library without a command: nothing starts it from the command line, and it is not the default until its [integration gate](../../.scratch/pci-01r/issues/49-aws-gate.md) passes and the owner approves the switch. Its read-only manifest is not a permission contract for the compatibility adapter.

## Current CLI: kubeconfig and managed clusters

Use a trusted kubeconfig, explicit context and dedicated read-only identity. Kubeconfig can contain executable credential plugins: inspect it and trust its origin before use. Do not disable TLS verification.

```bash
kubectl --kubeconfig audit-kubeconfig config get-contexts
scout kubernetes --config-file audit-kubeconfig --context audit --do-not-persist-config --report-dir reports/kspm --report-name cluster-audit
```

The compatibility adapter uses the Kubernetes SDK kubeconfig loader. Managed modes additionally authenticate to cloud APIs: --cluster-provider eks uses AWS default credentials, aks uses Azure CLI, and gke uses Google user authentication. These require separate cloud permissions and can collect additional cloud evidence. Do not assume kubeconfig alone authorises those calls.

### Federated kubeconfig preparation

The following are administrator/assessor preparation examples for the compatibility route, not verified support for the replacement's credential parser. Use a private new file and approved context; verify endpoint and CA independently.

**EKS:** authenticate with AWS SSO or a role profile, then generate a kubeconfig using AWS CLI. The EKS access entry or approved identity mapping must authorise the actual token identity; DescribeCluster alone does not grant Kubernetes access.

```bash
aws sso login --profile audit
aws eks update-kubeconfig --name CLUSTER --region REGION --profile audit --kubeconfig audit-eks --alias audit
scout kubernetes --config-file audit-eks --context audit --do-not-persist-config
```

**AKS:** use Entra authentication, not admin kubeconfig. Install the approved kubelogin plugin where required.

```bash
az login --tenant TENANT_ID
az account set --subscription SUBSCRIPTION_ID
az aks get-credentials --resource-group GROUP --name CLUSTER --file audit-aks
kubectl --kubeconfig audit-aks config get-contexts
scout kubernetes --config-file audit-aks --context CONTEXT --do-not-persist-config
```

**GKE:** use approved Google identity and the official GKE authentication plugin. Set KUBECONFIG to a private new file before running gcloud container clusters get-credentials CLUSTER --location LOCATION --project PROJECT. Inspect the resulting context and use explicit --config-file and --context. Cloud IAM and Kubernetes RBAC are distinct; managed authorisation modes may require additional administrator configuration.

These SDK/plugin workflows are not live-tested here. Never use cluster-admin or admin credentials for routine assessment.

## Independent replacement: what it supports

Verified offline with synthetic data only. No live cluster was tested.

**How it treats secret values.** It never requests Secret objects. The lists of Pods and other objects can contain secret values too, for example in environment variables, arguments and annotations. The scanner receives these lists, copies the approved fields out of them in memory and drops the rest. Errors, logs and the report get the approved fields only. Labels are kept: do not put secrets in labels.

| Topic | Supported |
|---|---|
| Cluster | One cluster per scan: a stable cluster ID, an explicit context name and the expected HTTPS origin. The origin in the kubeconfig must be the same. |
| Kubeconfig | One self-contained v1 file of at most 1 MiB with `certificate-authority-data`. No file references, proxy, TLS server name, YAML anchors or duplicate names. The current context is ignored. |
| Credentials | One bearer token, or one client certificate with an unencrypted key, both inline. |
| Expiry | Checked before each request if the caller declares it. A kubeconfig has no field for it; then the API server decides. |
| Never used | Exec plugins, auth providers, in-cluster or environment credentials, `.netrc`, proxies, redirects, impersonation, automatic refresh, disabled TLS checks. |
| Versions | Kubernetes 1.36 and 1.37, SDK 37.0.3 exactly, Python 3.14. On other versions a check that depends on the version reports "unknown"; an explicit violation is still reported. |
| Namespaces | All, or an explicit selection. A selection is reported as partial. |
| Lists | Pages of 250 objects. A page above 64 MiB, or one that is not valid, is a gap. |
| Temporary errors | Up to three attempts for a read, and at most ten seconds of waiting in a scan. What stays unread is a gap. |
| Known limit | For a live Pod the API does not show who added a token volume, so the check KSPM-ID-06 is "unknown" for it. It works for Deployments and other controllers. |

### Managed clusters

| Cluster | Kubeconfig of the cloud tool | What works |
|---|---|---|
| EKS | Rejected: `aws eks get-token` runs as an exec plugin | An explicit token or client certificate that the API server accepts |
| AKS | Rejected: `kubelogin` runs as an exec plugin | The same |
| GKE | Rejected: `gke-gcloud-auth-plugin` runs as an exec plugin | The same |
| Self-managed | Accepted if it is self-contained and has an inline token or client certificate | The same |

There is no built-in federation with AWS, Entra ID or Google. Use a short-lived token of a dedicated read-only identity, issued in a way that the cluster administrator approves. It is not renewed: if it expires during a scan, the rest of the scan is reported as gaps. Do not create a long-lived token to avoid this.

The replacement assesses what the Kubernetes API shows. It says nothing about the cloud settings of the control plane, IAM, Entra ID, Azure RBAC or Google IAM. Some managed modes hide nodes or restrict lists; that appears as a gap.

Details: [sign-in](../../.scratch/pci-10a/issues/03-auth.md), [managed clusters](../../.scratch/pci-10a/issues/12-managed.md), [versions](../../.scratch/pci-10a/compatibility-v1.md), [checks](../../.scratch/pci-10a/coverage-v1.md).

## Least-privilege RBAC for PCI-10A

Use the [manifest](../../.scratch/pci-10a/rbac/kspm-read-only.yaml) and the [list of operations](../../.scratch/pci-10a/permissions-v1.md) of the commit that you reviewed. A test compares the manifest with the requests that the adapter allows.

| Scope | Grants |
|---|---|
| Namespaced | list on 13 resource kinds: workloads, Pods, Services, ServiceAccounts, PVCs, Ingress, NetworkPolicies, Roles and RoleBindings |
| Cluster | list on eight kinds: Namespaces, Nodes, PVs, StorageClasses, ClusterRoles, ClusterRoleBindings, ValidatingAdmissionPolicies and their bindings |
| Discovery | get on ten exact non-resource paths |

No wildcard verbs/resources, Secret reads, writes, watch, exec, logs, attach, port forwarding, impersonation or token creation. The manifest defines roles only; it grants no access until bound.

RBAC limits which lists an identity can read, not which fields. An identity with these list grants can read literal environment values and annotations of every workload in scope, also outside the scanner. Protect its credential as you would protect those values, and keep it short-lived.

### Example bindings

An authorised cluster administrator reviews and applies the accepted role definitions, then binds the actual authenticated subject. Example for a federated user mapped to audit-user, in one approved namespace:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: piarun-audit
  namespace: audit-scope
subjects:
  - kind: User
    name: audit-user
    apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: ClusterRole
  name: piarun-kspm-namespaced-read
  apiGroup: rbac.authorization.k8s.io
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: piarun-audit-cluster
subjects:
  - kind: User
    name: audit-user
    apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: ClusterRole
  name: piarun-kspm-cluster-read
  apiGroup: rbac.authorization.k8s.io
```

The second binding grants cluster evidence and discovery, so it requires explicit cluster-scope approval. Bind the namespaced role separately in each approved namespace; never bind it cluster-wide merely for convenience. For service accounts use kind ServiceAccount, actual name and namespace, omitting apiGroup on the subject. RBAC grants are additive; inspect existing grants and managed authorisation modes.

### Verify effective access

Run as the actual scan identity, using the trusted kubeconfig and explicit context:

```bash
kubectl --kubeconfig audit-kubeconfig --context audit auth can-i list pods -n audit-scope
kubectl --kubeconfig audit-kubeconfig --context audit auth can-i list clusterroles
kubectl --kubeconfig audit-kubeconfig --context audit auth can-i get /apis
kubectl --kubeconfig audit-kubeconfig --context audit auth can-i list secrets -n audit-scope
kubectl --kubeconfig audit-kubeconfig --context audit auth can-i create pods --subresource=exec -n audit-scope
```

Expected yes for approved reads and no for prohibited access. Write a subresource with `--subresource`: `pods/exec` would ask about a Pod with the name `exec`. These are sample checks, not the entire matrix. Do not perform the forbidden operations themselves. The kubectl authorization check is separate from the scanner's allowed read-only transport.

## Important legacy limitation

The current compatibility adapter discovers listable resources broadly and may request cluster-wide lists, including Secret objects if authorised, then redact Secret data. Redaction after retrieval is not equivalent to never retrieving secrets. Do not grant Secret access or broad wildcard permissions. The replacement's namespace-scoped manifest may yield incomplete legacy results; do not broaden it to force completeness. RBAC controls endpoints, not returned fields; the replacement additionally requires approved evidence projections and explicit gaps when safe projection is unavailable.

Cloud control-plane posture belongs to AWS/Azure/GCP assessments, not proof from Kubernetes API evidence. Review denied reads, unsupported APIs and missing evidence. Remove temporary bindings after the engagement.

## References

- [Kubernetes RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)
- [Kubeconfig trust](https://kubernetes.io/docs/concepts/configuration/organize-cluster-access-kubeconfig/)
- [EKS kubeconfig](https://docs.aws.amazon.com/eks/latest/userguide/create-kubeconfig.html)
- [AKS kubelogin](https://learn.microsoft.com/en-us/azure/aks/kubelogin-authentication)
- [GKE cluster access](https://cloud.google.com/kubernetes-engine/docs/how-to/cluster-access-for-kubectl)
- [Current authentication source](../../ScoutSuite/providers/kubernetes/authentication_strategy.py)
