# PCI-09A isolated Azure bridge review

[Programme charter](../pci-programme/spec.md) · [Ticket 26](issues/26-engine-evidence.md) · [Rule review](rule-review.md) · [Assignment](authorization.md)

The owner assigned ticket 26 on local `ticket-50`. The baseline is `cbc876112` and the implementation is `00c6addad`. Nothing registers or
selects the bridge. The compatibility route, its rules, reports and exceptions are unchanged.

## What it does

| Part | Behaviour |
| --- | --- |
| `piarun/scan/azure/assessment.py` | Reads the tenant once and each verified subscription on its own, and gives each to the shared Assessment Engine. One `Results` per scope, because the paths and gaps of the model do not tell accounts apart. |
| `catalogue.py`, `source.py` | All 70 declared reads and 22 declared gaps in one catalogue. The assessment records each selected read with its API version, permission and whether it was enabled. One auth input serves every subscription. |
| `intake.py` | Refuses evidence of another account, partition or service. Merges equal observations. Contradicting ones decide nothing and stay in the assessment. |
| `object_index.py`, `relations.py`, `relation_specs.py` | 40 declared references between objects, such as role assignment to principal, NIC to VM or private endpoint to storage. A missing target is absent, unread, not selected, undeclared, external or ambiguous. |
| `ScoutSuite/bridge/azure_identity.py` | The path of an earlier report for the one rule with shown equivalence. It moves no exception. |

This adds no API call, permission or credential.

## Failures that the bridge prevents

- A subscription that could not be verified has a gap about no real service. Rules would have found nothing to check, and the required alert rule
  would have reported a missing alert. Now every finding about it is incomplete.
- A rule whose evidence no operation reads would have looked as if there were nothing to check. It is incomplete.
- Two management groups that list one built-in role would have ended the assessment with an error.
- A second subscription could not have used an auth input, because the stream can be read once.
- No visible subscription is not a complete assessment.

## Equivalence

| Earlier rule | Isolated rule | Result |
| --- | --- | --- |
| `storageaccount-account-allowing-clear-text` | `azure.storage.non-https-transfer-allowed` | **Equivalent** on both routes in six cases: insecure, secure, missing value, denied, empty and mixed. Same accounts, level and incompleteness. Has an alias. |
| `keyvault-not-recoverable` | `azure.key-vault.purge-protection-disabled` | Different only if soft delete is not reported and purge protection is on: the earlier rule flags such a vault. |
| `keyvault-rbac-authorization-disabled` | `azure.key-vault.legacy-authorization-mode` | Same outcomes, different level. |
| `sqldatabase-databases-no-transparent-data-encryption` | `azure.sql.database-tde-disabled` | Different. The earlier rule flags a missing state. |
| `appservice-http-allowed` | `azure.app-service.https-only-disabled` | Different level, and the isolated rule also checks slots. |
| `sqldatabase-servers-no-ad-admin-configured` | `azure.sql.entra-administrator-missing` | 2027-01-01 comparison found different evidence requirements. A nonempty legacy administrator can have an incomplete ARM identity. The independent rule returns unknown for an incomplete administrator. No alias. |
| `storageaccount-soft-delete-enabled` | `azure.storage.blob-soft-delete-required` | 2027-01-01 comparison found distinct requirements. Seven days passes the legacy enabled check and fails a 14-day recovery profile. No alias. |
| `aad-users-create-security-groups-disabled`, `network-watcher-not-enabled`, `network-watcher-not-provisioned`, `virtual-machines-managed-disks` | None | No isolated counterpart. |

The owner decided about the four different rules on 2026-12-31. None of them gets an alias, so their earlier exceptions are listed as not applied and
have to be decided again.

| Isolated rule | Decision |
| --- | --- |
| `azure.key-vault.purge-protection-disabled` | Change: a setting that Azure does not report is insecure, and so is a vault with soft delete off. Implemented in `1c07ff7d0`. |
| `azure.key-vault.legacy-authorization-mode` | Change: a setting that Azure does not report counts as access policies. The level stays "review". Implemented in `1c07ff7d0`. |
| `azure.sql.database-tde-disabled` | Keep. A missing state is unknown. |
| `azure.app-service.https-only-disabled` | Keep, with slots and level "warning" |

The owner first decided to keep the access model rule and to ignore soft delete. After a check of Microsoft's documentation, the owner approved both changes.
The [requirement](key-vault-rule-requirement.md) has the facts. The SQL Entra administrator and Blob soft-delete comparisons establish distinct behavior. Their historical disposition still needs an owner decision.

Since the change, both Key Vault rules answer almost like the earlier ones, as the first table says. In the compared cases, the
earlier rules flag every vault that the new ones flag. The owner still decided on 2026-12-31 to keep them separate: they get no alias, and earlier exceptions
for them have to be decided again.

## Verification

Guarded offline runs with Windows Python 3.14.4 and pytest 9.0.3, on `00c6addad`, with `python -B -m pytest -q -p no:cacheprovider --tb=short`:

| Selection | Result |
| --- | --- |
| `tests/contract/test_azure_bridge_*.py`, `tests/test_pci09a_azure_bridge_*.py` | 46 passed, 70 subtests |
| `tests/contract/test_azure_rule_*.py`, `test_azure_foundation_*.py` | 70 passed, 246 subtests |
| Collectors, legacy Azure provider and compatibility modules | 44 passed, 12 subtests |
| Engine, evidence, ledger, import boundaries and M07 preservation | 52 passed |
| `tests/test_bridge_evidence.py`, `tests/test_bridge_gaps.py` | 47 passed |

- The existing `dateutil` deprecation warning remains. No test failed or was skipped in these runs.
- Eleven safeguards were removed one at a time, and a test failed for each.
- Architecture ratchet: 1,773 files, 0 problems, with `mccabe` 0.7.0 from the local pip cache in a temporary folder. Ledger: 790 governed files,
  126 entries. Inherited lines against `cbc876112`: 50,003, 0 problems. Import boundaries: 0 problems. The new modules parse with Python 3.11 grammar.
- Importing the AWS provider, the shared parts and the evaluation of the scanner loads no Azure module of this workstream.
- 4,000 synthetic NICs with references took about half a second on this computer. This shows no quadratic growth and nothing about Azure.

## Limits

- **Schema 1 keeps one observation for each resource.** Status, numbers, paths, keys and gaps survive. If one NSG has two flagged rules, the saved form
  has the evidence of one. The typed result has both. The mapping is shared, so [ticket 27](issues/27-cli-report-compatibility.md) has to settle this before a report uses the bridge.
- Relations and disputed observations are in the typed assessment only. No report shows them yet.
- A principal that is not found is never called deleted, because the catalogue declares gaps of its service principal read. The administrator of a SQL
  server is no relation, because its identifier can be an application ID.
- A relation says what the configuration names. It proves neither reachability nor effective access.
- Subscriptions are read one after another. Region selection makes missing ARM targets "not selected".
- The cross-provider gate stays blocked by the missing `pkg_resources` of the GCP SDK. Live behaviour, packaging, Actions and the full suite were not checked.
- **The review is by the author.** The session had read inherited collectors, so the ledger says `inherited-source`. It opened no inherited rule file and
  wrote no rule. Independent review of the new parts is pending in [ticket 29](issues/29-independent-review.md).

Added on 2026-12-31: ticket 27 settled the limit of schema 1 and shows relations and disputed observations, see the [report review](report-review.md).

## Rollback

Revert `00c6addad`. Nothing else uses the new modules. There is no pushed or integration SHA. [Ticket 49](../pci-01r/issues/49-aws-gate.md) still gates integration.
