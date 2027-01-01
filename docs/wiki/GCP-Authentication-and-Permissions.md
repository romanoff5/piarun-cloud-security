> **Historical migration reference — not current product guidance.** These instructions describe the inherited development checkout, not the target independent distribution. The provider(s) are deferred and unsupported in the target product. Do not use this page as a supported installation or assessment procedure.

# GCP authentication and permissions

[Home](Home.md) | [CLI reference](CLI-Reference.md)

GCP currently uses the compatibility adapter. Its independent rewrite is deferred; this guide does not change its implementation or claim modern federation has passed integration tests.

## Authentication contract

The current adapter calls google.auth.default() in both modes. --user-account uses Application Default Credentials (ADC); --service-account FILE sets GOOGLE_APPLICATION_CREDENTIALS to that file before ADC resolution and marks the credential as a service account. These flags are mutually exclusive. The SDK may discover other credential types, but that does not prove every collector supports them.

### Interactive ADC

On an authorised assessor workstation, configure ADC for the intended identity:

```bash
gcloud auth application-default login
scout gcp --user-account --project-id PROJECT_ID --report-dir reports/gcp --report-name gcp-audit --strict-completeness
```

gcloud auth login alone does not configure ADC. Existing GOOGLE_APPLICATION_CREDENTIALS can override the local ADC file; check configuration without printing credentials. Verify the intended principal, project and quota project. ADC may also discover an attached workload identity; do not rely on ambient identity selection for customer assessments.

### Service account key (legacy)

```bash
scout gcp --service-account /private/path/credentials.json --project-id PROJECT_ID --no-browser --strict-completeness
```

Use only an approved credential file, never commit it, and prefer short-lived identity over downloadable keys. Restrict file permissions and follow the owner's revocation/rotation process. Do not supply a key's contents as arguments.

### Impersonation and federation

Google supports short-lived service account impersonation and Workload Identity Federation. An approved assessor can prepare impersonated ADC with gcloud auth application-default login --impersonate-service-account SERVICE_ACCOUNT_EMAIL, then use --user-account with explicit project scope. The source principal needs the appropriate token-creation permission on the specific service account (commonly roles/iam.serviceAccountTokenCreator for user impersonation); the impersonated identity needs only assessment permissions.

For external workloads, configure a restricted workload identity pool/provider with issuer, audience and attribute conditions, and use an official external-account ADC configuration. For service account impersonation through federation, grant roles/iam.workloadIdentityUser to the specific approved federated principal on the target service account as appropriate. Direct federation uses resource IAM grants instead. Use a trusted credential configuration; it may reference external credential sources. Never accept arbitrary configurations from untrusted parties.

These are Google ADC preparation mechanisms, not verified end-to-end scanner features. The compatibility adapter and its collectors must be tested with the exact credential type before production use. Do not assume --service-account accepts every external-account configuration safely merely because google-auth can parse it. No dedicated impersonation or federation flag is exposed.

## Scope

| Flag | Scope |
|---|---|
| --project-id | One explicit project; preferred |
| --folder-id | Projects beneath a folder |
| --organization-id | Projects beneath an organisation |
| --all-projects | All visible projects; only with explicit approval |

Without explicit scope the adapter may infer a default project. Folder and organisation discovery use compatibility Resource Manager APIs and recursive enumeration; verify actual coverage, especially denied child folders and pagination. Never infer complete organisation coverage from a successful scan.

## Candidate read-only permissions

The exact minimum depends on enabled collectors, SDK/API versions and scope. The following are starting points, not a validated custom role.

| Evidence | Candidate permission or role |
|---|---|
| Project discovery | resourcemanager.projects.get, resourcemanager.projects.list |
| Folder discovery when approved | resourcemanager.folders.get, resourcemanager.folders.list |
| Project IAM policy | resourcemanager.projects.getIamPolicy |
| Enabled APIs | serviceusage.services.list |
| Quota project, when required | serviceusage.services.use |
| Security configuration and IAM | roles/iam.securityReviewer, reviewed for scope |
| Compute configuration | roles/compute.viewer, reviewed for scope |
| Other services | Derive exact metadata get/list permissions from enabled collectors |

Prefer narrowly scoped custom permissions after operation review. Do not assume roles/viewer is a safe minimum: broad predefined roles may include access to data or other unnecessary permissions. Review Cloud Storage, BigQuery, SQL, KMS, DNS, logging, monitoring, Functions and Redis collectors individually. Do not grant object contents, query execution, secret access, decryption, key creation, writes or broad administration merely to complete a scan. If a compatibility collector requires prohibited data access, omit it and record the coverage gap.

An authorised administrator grants permissions to the actual assessment identity at the approved project or hierarchy scope. Impersonation permission belongs to the source identity on the target service account, not to the scanner's resource role. Avoid organisation-wide inheritance for project-only work.

Review API enablement and quota configuration separately; enabling an API is an administrative change. Use --strict-completeness and inspect evidence; legacy coverage limitations remain. No GCP-specific preflight or verified minimum policy is claimed.

## References

- [Application Default Credentials](https://cloud.google.com/docs/authentication/application-default-credentials)
- [Local ADC setup](https://cloud.google.com/docs/authentication/set-up-adc-local-dev-environment)
- [Workload Identity Federation](https://cloud.google.com/iam/docs/workload-identity-federation)
- [IAM permissions reference](https://cloud.google.com/iam/docs/permissions-reference)
- [Authentication source](../../ScoutSuite/providers/gcp/authentication_strategy.py)
- [Scope and service discovery](../../ScoutSuite/providers/gcp/facade/base.py)
