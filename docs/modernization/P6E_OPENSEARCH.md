# P6-E: OpenSearch Service

New AWS service `opensearch`: every OpenSearch Service domain, Elasticsearch versions included. It is part of the default scan.
OpenSearch Serverless is a separate AWS API and is **not** assessed.

## Collection

`ListDomainNames` returns every domain name without pages. `DescribeDomains` is then called with five names at a time.

| Stored | Not stored |
|---|---|
| ID, name, ARN, engine version, state, endpoints, custom endpoint and certificate, VPC, subnets, security groups, access policy, fine-grained access control, anonymous access, internal user database, SAML, Cognito, encryption at rest and KMS key, node-to-node encryption, HTTPS and TLS policy, log publishing, service software version and update | Cluster size, storage, snapshot and tuning options, change progress (no security meaning); SAML metadata. AWS never returns the master password |

A failed list or description is recorded as a collection gap in that Region. A domain that was listed but not described stays in
the report with `configuration_status` = `failed`, and every rule calls it unknown.

New IAM actions: `es:ListDomainNames` and `es:DescribeDomains` (access level List). They are in the published policy. A role that
uses the previous policy files gets a collection gap for this service until it is updated.

## Rules

All six are on in `default` and `detailed`.

| Rule | Level | Flagged when |
|---|---|---|
| `opensearch-domain-open-to-everyone` | danger | Public endpoint, a policy that allows everyone without a condition that limits the callers, and no login (no fine-grained access control, or anonymous access is on) |
| `opensearch-domain-not-encrypted-at-rest` | warning | Encryption at rest is off |
| `opensearch-domain-without-node-to-node-encryption` | warning | Node-to-node encryption is off |
| `opensearch-domain-https-not-required` | warning | HTTP is accepted |
| `opensearch-domain-weak-tls` | warning | The endpoint accepts TLS 1.0 |
| `opensearch-domain-without-audit-logs` | review | Audit logs are not published |

A value that AWS did not return, an unreadable policy and an unknown TLS policy name are unknown, never secure.

## Limits

- Conditions are judged since 2026-12-25. An Allow is limited only if its condition names fixed networks, organizations or accounts; a conditional Deny counts only if just such callers are left.
  Other conditions, for example on the time or on multi-factor sign-in, do not count as a limit of an Allow.
- For a domain in a VPC the security groups are listed but not analysed.
- Tags are not collected; that needs one more call for each domain.
- Not run against a live account.

Rollback: revert the commit. Older reports have no `opensearch` section and still open.
