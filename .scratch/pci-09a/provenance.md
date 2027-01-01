# Azure provenance inventory

[Spec](spec.md) · [Programme charter](../pci-programme/spec.md) · [Ledger requirements](../../docs/pci/PROVENANCE-GOVERNANCE.md)

## What exists at the reviewed commit

The [historical PCI-01 inventory](../../docs/pci/PCI-01/PCI-01-PROVENANCE-INVENTORY.csv) and [analysis](../../docs/pci/PCI-01/PCI-01-PROVENANCE-ANALYSIS.md)
provide classifications at an earlier baseline. For this plan, compare the pinned `origin/main` commit against upstream revision
`7909f2fc6186063e5c9e7ddef8c4d7d1072c8f3d` named by [CHANGES.md](../../CHANGES.md). Run `git diff --name-status <upstream> <base> -- ScoutSuite/providers/azure ScoutSuite/output/data/html/partials/azure` and trace additions with `git log --diff-filter=A` on individual paths. The combined trees contain 228 tracked files, of which 219 are unchanged at the same path and nine are modified. This comparison supports classification and gives a reproducible snapshot. It does not settle the origin of each local change or the rights to distribute it.

| Area | Classification and evidence | Disposition |
| --- | --- | --- |
| Azure authentication, provider orchestration, subscriptions, registration, utilities and metadata | Inherited. Azure root (six files), facade base, shared base adapters and service registration. Public cloud authority/audience and tenant inference remain legacy behavior. | Specify the observable contract, preserve the compatibility entry point, replace Azure-specific implementation and separate legacy production wiring through the bridge. |
| Azure facades and resources | 15 facade and 83 resource files. Mixed files in these groups are `facade/{securitycenter,sqldatabase,storageaccounts}.py` and the SQL resource files `database_threat_detection_policies.py` and `server_security_alert_policies.py`. Other tracked files coincide with the upstream reference. | Replace inherited expressions, retain valid local behavior. Audit the M11 SDK operation selection, SQL normalization and alert handling from `32356b3c4` and `9798a2650` at symbol level. Retain independently proven logic where useful and move it only after evidence supports that. |
| Azure findings, conditions, rulesets | 81 finding files and three condition files match upstream. Five ruleset files, including inherited default, filters and CIS historical profiles. `cis-1.2.0.json` is mixed by E-45 / `f0f8ca491` profile-selection repair. | Preserve tested ruleset membership/levels and identifiers for compatibility. Specify independently authored conditions, texts, evidence and modern profile. Keep older results readable. |
| Azure report templates | 35 partials. `c41c308ed` adjusted Handlebars parent paths in the subscription menu, NIC and subnet partials. `90404c51d` changed the subscription menu only. | Historical renderer stays in compatibility path. Reuse shared owned viewer work. Replace inherited Azure template expression for the independent route after field, navigation and escape checks. |
| Optional Azure integrations | Registration attempts proprietary Application Gateway, Load Balancer and Redis facades/resources. Those implementations are absent from this tree. | Expose capability limits. Any public replacements or extra scope use separate decisions. Review the Redis dependency once the legacy profile can shed it. |
| Piarun runtime and Assessment Engine | Retain typed model and contracts, independently authored engine (`24efefb44`), run context moved in `e5cc2aeb1`, declared rules and shared offline/exception/report handling. See the [engine ledger](../../docs/pci/ledger/pci04-engine.json), [model ledger](../../docs/pci/ledger/pci03-model.json) and [mapping ledger](../../docs/pci/ledger/pci03-schema-1.json). | Reuse by dependency direction. Compatibility bridge (`e89129cb5`) and legacy asset boundaries require their own provenance; presence of a shared component in the checkout does not prove it belongs in an independent Azure artifact or needs replacement. |
| Dependencies and source notices | E-56 / [62](../pci-01r/issues/62-azure-identity-advisory.md) updated Identity and MSAL extensions, and the M11 SQL changes are already present. Azure SDKs/Graph are third-party. | Preserve the advisory fix, validate licences and pin changes individually. Keep GPL notices, CHANGES, third-party notices and report licence material. |

## Test evidence and limits

| Evidence at baseline | What it covers | What PCI-09A still needs |
| --- | --- | --- |
| [Legacy Azure provider tests](../../tests/test_azure_provider.py) and [main tests](../../tests/test_main.py) | Upstream-derived mock tests for CLI/password selection. Main also has a credentialed entry. | Keep legacy evidence; replace inherited test expression where relevant. Audit targets and exclude credentialed tests from Azure offline validation. |
| [Characterization](../../tests/test_characterization.py), `14344de31`, [Azure fixture](../../tests/data/characterization/azure.json) | Owned synthetic storage behavior. | Expand to all public services and auth selections with strict SDK or transport shapes. |
| [M11 SQL tests](../../tests/test_m11_sdk_compatibility.py) and [M07 preservation test](../../tests/test_m07_deferred_provider_preservation.py) (`019437ae4`) | Owned SQL operation, ARM shape and empty-alert regression. M07 catches unplanned source and dependency drift. | Preserve behavior and old files; change only explicitly scoped assertions after migration. Keep GCP baseline protection. |
| [PCI-02 harness](../../tests/contract/test_harness.py), [legacy adapter](../../tests/contract/adapter_current.py), [schema](../../tests/contract/test_schema.py) and [mapping](../../tests/contract/test_mapping_accounts.py), `cb7e1ced3` | Owned synthetic storage-to-finding and shared schema coverage. The legacy adapter deliberately imports the inherited implementation. | Keep expected cases and extend stable interfaces; store additional new provider and contract test provenance separately. |
| [Missing values](../../tests/test_pci02a_missing_values.py), [earlier reports](../../tests/test_pci02a_earlier_reports.py), [logged errors](../../tests/test_pci02a_logged_errors.py), [ruleset repair](../../tests/test_repaired_rule_files.py) and [offline guard](../../tests/offline.py) | Owned regressions for unknown, gaps during storage update/replay, historical profile behavior and transport isolation. | Extend to Graph, subscription-level denial, later-page failures, exception migration and all touched Azure HTML links/evidence. |

These are statically reviewed checks. Their coverage and historical runs do not establish that the current baseline passes or that every
Azure service has contract evidence. The broad phase-level claims in tickets 51–52 about gaps predate some bridge regressions. The existing
shared bridge can preserve some logged failures, while current Azure facades still fold certain responses into empty/absent data and the
Graph facade does not follow all pages. Independently test both retained and corrected behavior.

## Independent roles and evidence handoff

The planning/reviewer role has read inherited provider code, rule identifiers and report paths. During implementation a specifier may read
inherited sources to describe required behavior, public IDs, exceptions, output contracts and independent synthetic examples. Give writers
only reviewed requirements, glossary, official sources, SDK models, independently authored shared contracts and approved fixtures in a
separate clean workspace. Exclude old rules, tests, templates, history and source paths with inherited code. Keep the compatibility
adapter and comparison fixtures with reviewers. An independent checker reviews outputs, compares legacy behavior and searches for
similarity against the pinned reference. The checker records dispositions and requests revisions through the requirements; the checker
does not write replacement conditions/text. Use the existing [PCI-06 role pattern](../pci-06/spec.md#who-reads-and-who-writes) as evidence
of separation. Record sources, exposure, author, reviewer, limits and path ownership in the ledger. Unresolved local authorship remains
mixed pending owner or reviewer evidence. Keep notices and report attribution through retirement as applicable.

## 2027-01-01 checkpoint

The primary session read the historical crosswalk, reviewed receipts, and inspected the owned Azure catalogue and report code.
It classified coverage without editing Azure rule conditions, rule text, fixtures for inherited rules, or legacy adapter sources.
The tag-filter repair used the existing Azure projection and replay contracts and Microsoft's tag guidance. The existing
[subscription](../../docs/pci/ledger/pci09a-subscription.json), [report](../../docs/pci/ledger/pci09a-report.json) and
[report test](../../docs/pci/ledger/pci09a-report-tests.json) entries record the follow-up and pending independent review.

The compatibility route still carries 81 finding definitions, three shared conditions, its default profile and filters, inherited
provider/SDK paths and Azure report templates. Three historical CIS profiles were retired under E-91. The isolated Azure route
still uses a ScoutSuite CLI/report bridge for opt-in wiring. Installed artifact and licensing independence remain acceptance items.

The [independent ticket 29 reviewer](issues/29-independent-review.md) did not edit code. The primary author read the existing Azure
owned filter, two inherited predicates solely to make synthetic reviewer comparisons, and official API contracts to classify gaps.
No rule condition, text, ID, level, alias or permission changed.
The current Git inventory contains 225 legacy Azure paths in the provider and template trees. This comprises 104 provider
files, 81 findings, three conditions, two ruleset files and 35 report templates. Four Azure bridge modules remain outside
those trees. The provider file count includes locally modified code and does not attest that every file matches upstream. The [alias test ledger](../../docs/pci/ledger/pci09a-bridge-aliases.json)
records the comparison exposure. The targeted verdict does not extend to an installed package.
