# Azure collector compatibility and provenance

[Programme charter](../pci-programme/spec.md) · [Initial inventory](provenance.md) ·
[Foundation review](foundation-review.md) · [Collector assignment](authorization.md#collector-assignment-2026-12-31)

This is a reviewer record. The clean-room writers did not read inherited code, tests, rule expressions or templates.
The comparator is the unchanged compatibility route in recorded commit `1761c37a`. Its guarded baseline passed
67 tests and 57 subtests on Windows Python 3.14.4. The known cross-provider GCP environment failure is recorded in
[foundation environment evidence](foundation-environment.md).

## Identifier and evidence boundary

The existing Azure CLI, provider keys, report identifiers, exceptions and route remain unchanged. The new isolated route
uses the corresponding service keys and retains full documented Azure resource IDs, directory object IDs and original
scope evidence in typed inventory. Case normalization, if applicable, only affects internal comparison and ordering.
Neither current compatibility results nor earlier reports get rewritten. A mapping from full internal IDs to historical
report item identities needs per-service evidence and verified semantics before adoption in tickets 26–27. New collectors
do not issue compatibility aliases or migrate rule IDs or exceptions.

## Each mixed path retained

The following paths are the nine file-level differences in the Azure provider and Azure report partial trees against the
upstream revision in [CHANGES.md](../../CHANGES.md). The independently verified changes are kept together with their
attribution in the compatibility route. A disposition here is for isolated collector work only.

| Existing file | Local change evidence | Collector-stage disposition |
| --- | --- | --- |
| `facade/storageaccounts.py` | `d77175094` fixes the activity-log UTC timestamp construction for Python 3.14. | Preserve existing behavior. Ticket 12 uses safe account key-creation/rotation metadata where exposed. It does not duplicate activity-log collection or infer rotation from inaccessible evidence. |
| `facade/securitycenter.py` | `d77175094` removes a return from cleanup that could suppress compliance collection failure. | Preserve existing file. Ticket 17 records scoped collection gaps in the new runtime and keeps pricing and assessment status distinct from a compliance conclusion. |
| `facade/sqldatabase.py` | `32356b3c4` adds the local SDK4 operation and normalization adaptation to the inherited facade. | Keep that adapter and its prior tests. Ticket 14 maps documented REST fields in the isolated route. Do not copy or replace the local compatibility helper. |
| `resources/sqldatabase/database_threat_detection_policies.py` | `7ef15652e` fixes SDK-shaped empty alert settings and destinations. | Preserve the earlier finding semantics in the compatibility route. An unavailable or retired alert-policy detail in ticket 14 is a collection gap. |
| `resources/sqldatabase/server_security_alert_policies.py` | `9798a2650` makes the equivalent handling explicit for the server SDK model. | Preserve the file and test. Match server and database policy scope separately before any eventual rule migration. |
| `rules/rulesets/cis-1.2.0.json` | `f0f8ca491` contains the local profile membership repair. | Preserve the profile and identifiers through tickets 08–19. Any change belongs to later rule acceptance. |
| `left_menu_for_subscription.html` | `c41c308ed` adjusts Handlebars parent paths. `90404c51d` updates subscription navigation styling. | Keep the local changes and inherited notice. No viewer change in collector work. |
| `services.network.subscriptions.id.network_interfaces.html` | `c41c308ed` adjusts the local NIC template's parent path. | Preserve template lineage and local change. Ticket 10 supplies stable NIC and subnet relationships in typed inventory. |
| `services.network.subscriptions.id.virtual_networks.id.subnets.html` | `c41c308ed` adjusts the local subnet template's parent path. | Preserve template lineage and local change. Review compatibility only when the independent path is wired into reporting. |

Azure credentials, facades, preprocessing, legacy views and historical rule texts remain in the compatibility tree. New
collector evidence does not establish independent distribution or change copyright notices.
