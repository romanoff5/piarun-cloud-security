# Kubernetes authentication and RBAC

[Home](Home.md) | [CLI reference](CLI-Reference.md)

## Choose the implementation

Current main uses the compatibility adapter. The independent PCI-10A replacement is developed on ticket-58 and is not the default installed scanner until its integration gate and owner approval. Its read-only manifest is not a permission contract for the legacy adapter.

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

## Independent replacement: verified isolated contract

[Authentication acceptance](https://github.com/romanoff5/piarun-cloud-security/blob/ticket-58/.scratch/pci-10a/issues/03-auth.md) specifies explicit target account, context and expected HTTPS origin, inline CA and explicit bearer token or client certificate/key. Declared expiry is checked. Exec plugins, ambient discovery, automatic refresh and TLS bypass are excluded from that accepted slice. [Managed compatibility evidence](https://github.com/romanoff5/piarun-cloud-security/blob/ticket-58/.scratch/pci-10a/issues/12-managed.md) covers synthetic managed/self-managed variants, not live federated login. Do not pass an exec-based cloud kubeconfig to the replacement expecting it to work. Use only its approved credential input once integrated; never extract long-lived credentials as a workaround. Direct federation/refresh needs separate verified support.

## Least-privilege RBAC for PCI-10A

Use the [accepted manifest](https://github.com/romanoff5/piarun-cloud-security/blob/ticket-58/.scratch/pci-10a/rbac/kspm-read-only.yaml) and [operation matrix](https://github.com/romanoff5/piarun-cloud-security/blob/ticket-58/.scratch/pci-10a/permissions-v1.md). Pin the reviewed branch commit before provisioning; use the integrated version when available.

| Scope | Grants |
|---|---|
| Namespaced | list on 13 resource kinds: workloads, Pods, Services, ServiceAccounts, PVCs, Ingress, NetworkPolicies, Roles and RoleBindings |
| Cluster | list on eight kinds: Namespaces, Nodes, PVs, StorageClasses, ClusterRoles, ClusterRoleBindings, ValidatingAdmissionPolicies and their bindings |
| Discovery | get on ten exact non-resource paths |

No wildcard verbs/resources, Secret reads, writes, watch, exec, logs, attach, port forwarding, impersonation or token creation. The manifest defines roles only; it grants no access until bound.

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

Expected yes for approved reads and no for prohibited access. These are sample checks, not the entire matrix. Do not perform the forbidden operations themselves. The kubectl authorization check is separate from the scanner's allowed read-only transport.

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
