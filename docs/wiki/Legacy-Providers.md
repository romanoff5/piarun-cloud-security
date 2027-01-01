> **Historical migration reference — not current product guidance.** These instructions describe the inherited development checkout, not the target independent distribution. The provider(s) are deferred and unsupported in the target product. Do not use this page as a supported installation or assessment procedure.

# Compatibility providers: Alibaba Cloud, Oracle Cloud and DigitalOcean

[Home](Home.md) | [CLI reference](CLI-Reference.md)

These providers retain inherited Scout Suite compatibility implementations during the transition. Their modernisation is deferred. Parser availability and source inspection do not establish current live compatibility, complete coverage or an exact least-privilege policy. Use only approved non-administrative assessment identities.

## Alibaba Cloud (aliyun)

The current adapter uses AccessKeyCredential and STS GetCallerIdentity. It prompts for missing key components; the secret prompt is hidden.

```bash
scout aliyun --access-keys --report-dir reports/aliyun --report-name aliyun-audit --strict-completeness
```

Use a dedicated RAM identity. Confirm the intended account before assessment. Do not use the root account. Review RAM read-only permissions for enabled services, restricting actions and resources where supported. ReadOnlyAccess is a broad candidate, not a verified minimum or a guarantee of safe metadata-only access. The current authentication implementation does not accept an STS session token or RAM role federation directly; do not pass temporary key pairs without their required token.

[RAM documentation](https://www.alibabacloud.com/help/en/ram/) | [Authentication source](../../ScoutSuite/providers/aliyun/authentication_strategy.py)

## Oracle Cloud Infrastructure (oci)

The adapter loads an OCI SDK configuration profile and verifies the configured user through IdentityClient.get_user. Use a dedicated API-signing identity with protected private key and a named profile.

```bash
scout oci --profile audit --report-dir reports/oci --report-name oci-audit --strict-completeness
```

The standard SDK configuration contains tenancy, user, fingerprint, region and key_file. The compatibility adapter also recognises compartment-id in the profile as its scope input; otherwise it uses the tenancy. Verify actual collector scope before use. Do not assume a compartment setting limits every API call.

An authorised OCI administrator should grant only required inspect/read permissions for approved resource families and compartments, including the identity read required for authentication. Inspect and read differ by resource type; derive the actual policy from collector operations. Do not grant manage all-resources or secret/data retrieval. Instance principals, resource principals and session-token signers are not explicitly implemented by this authentication strategy.

[OCI SDK configuration](https://docs.oracle.com/en-us/iaas/Content/API/Concepts/sdkconfig.htm) | [OCI policy reference](https://docs.oracle.com/en-us/iaas/Content/Identity/Reference/policyreference.htm) | [Authentication source](../../ScoutSuite/providers/oci/authentication_strategy.py)

## DigitalOcean (do)

The adapter uses a personal access token and verifies it through the account API. Spaces is optional and uses separate S3-compatible credentials. Without both Spaces credentials the adapter skips that service; when provided it performs a bucket-list authentication check.

```text
scout do --token TOKEN --report-dir reports/do --report-name do-audit --strict-completeness
```

TOKEN is a placeholder, not a literal credential. The current CLI passes the token as an argument, which can expose it to process inspection, shell history and execution logs. Use only a trusted isolated host and a short-lived, narrowly scoped token; do not paste actual tokens into shared terminals or automation logs. No secure prompt or environment-token interface is claimed. If this exposure is unacceptable, do not use the current CLI route.

Select read-only custom token scopes for the account and approved resource types. Do not grant write/delete scopes. Spaces keys are independent of API tokens; omit them unless Spaces assessment is authorised and the exact access boundary is reviewed. The current flags are --access_key and --access_secret; these have the same argument exposure concern. A bucket-list operation does not justify access to object contents.

[DigitalOcean API tokens](https://docs.digitalocean.com/reference/api/create-personal-access-token/) | [Spaces access](https://docs.digitalocean.com/products/spaces/how-to/manage-access/) | [Authentication source](../../ScoutSuite/providers/do/authentication_strategy.py)

## Common acceptance limitations

Use explicit approved identities, private output directories and the installed CLI help. Inspect denied operations, skipped services and incomplete evidence. No exact deployable least-privilege policy is certified for these compatibility providers. Do not broaden access to compensate for outdated APIs or missing collector coverage. Remove temporary access after the engagement. See [Troubleshooting](Troubleshooting.md) and [Reports](Reports-and-Evidence.md).

No live provider tests were performed for this documentation.
