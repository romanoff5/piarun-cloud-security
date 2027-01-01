# 57 — Google Cloud: rules

Status: needs-triage
Phase: PCI-09B. Size: L. Blocked by: [55](55-gcp-collectors-1.md), [56](56-gcp-collectors-2.md).
Approval: As for the foundation ticket.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

119 inherited rule files get independent conditions, texts and evidence policies.

## Scope

- Reasoned list as for AWS. IDs stay. Batches of about ten rules.

## Tests

- Four cases for each rule; canonical comparison.

## Acceptance

- No inherited condition or text is left.
- The artefact checks of the AWS gate pass for the distribution of this provider.
- **Mandatory (X-01, E-102):** the section below is met. PCI-09B cannot be accepted without it.

### Mandatory: effective Public Access Prevention (X-01)

Today `cloudstorage-bucket-allUsers` and `cloudstorage-bucket-allAuthenticatedUsers` treat `inherited` as if it were `enforced`, so an open bucket with the default setting counts as clean. `inherited` protects nothing by itself. It says that the constraint `storage.publicAccessPrevention` of the organization policy decides: the value of the project, else of the folder, else of the organization, and [without any value there is no prevention](https://docs.cloud.google.com/storage/docs/public-access-prevention#inheritance).

For a bucket whose policy or access control lists name `allUsers` or `allAuthenticatedUsers`:

| Setting of the bucket | Effective constraint | Result |
|---|---|---|
| `enforced` | any | not public. The entries stay in the policy and are worth naming, because they work again when the prevention ends |
| `inherited` | enforced at the project, a folder or the organization | not public. The evidence names the level |
| `inherited` | known, and not enforced or not set at any level | **public: flagged** |
| `inherited` | not read, refused, or only a part of the levels seen | **UNKNOWN**: incomplete, never passed |
| missing, or a value that is not known here | any | **UNKNOWN** |

- The report keeps the setting of the bucket, the effective value, the level it comes from, and why something is unknown.
- **Tests:** each row, for both principals and for policy and access control lists; the nearest level wins, also where a project turns off what the organization enforces; a refused request; a project without an organization. Every test of the first false clean result has to fail with the present code.
- **To settle at the start of PCI-09B:** which request gives the effective value, and which permission it needs. A new permission needs the word of the owner. Without it, `inherited` stays UNKNOWN.
- The present Google Cloud code is not changed before that phase.

## Rollback

Select the former ruleset version.
