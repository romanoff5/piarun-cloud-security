# Piarun Cloud Security — User documentation

Start with the [product README](../../README.md). This versioned documentation is the source for the planned GitHub Wiki.

## AWS

- [AWS authentication](AWS-Authentication.md): SSO, temporary credentials, cross-account roles and workload identities.
- [AWS permissions](AWS-Permissions.md): least-privilege policies, trust relationships and preflight.

- [AWS assessment examples](AWS-Assessment-Examples.md): scoped, cross-account, multi-account and remediation workflows.

## Azure and Kubernetes

- [Azure authentication and permissions](Azure-Authentication-and-Permissions.md): Entra ID, federation, ARM and Graph access.
- [Kubernetes authentication and RBAC](Kubernetes-Authentication-and-RBAC.md): kubeconfig, managed clusters and independent read-only permission contract.

## Roadmap — deferred platforms

- Google Cloud — planned independent implementation; not supported in the target distribution.
- Alibaba Cloud, Oracle Cloud and DigitalOcean — planned independent implementations; not supported in the target distribution.

## Using the scanner

- [CLI reference](CLI-Reference.md): public flags, providers and exit codes.
- [Reports and evidence](Reports-and-Evidence.md): interpretation, replay, exports and comparison.

- [Troubleshooting](Troubleshooting.md): installation, identity, permissions, incomplete evidence and reports.

## Existing guides

- [Installation and rollback](../releases/TASK14_INSTALL.md)
- [Report export and comparison](../report-tools.md)
- [Documentation roadmap](../wiki-plan.md)

Examples are source-verified unless otherwise stated; no live assessment is implied.
