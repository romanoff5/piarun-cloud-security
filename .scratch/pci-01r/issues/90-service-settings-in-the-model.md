# 90 — Settings of a service in the model

Status: done
Phase: PCI-04. Size: S. Blocked by: -. Session: **new, without inherited code**.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A rule can look at a setting that belongs to an account or a Region and to no resource, for example a password policy.

## Scope

- `piarun.model`: settings of a service with place, value and gaps, as immutable objects.
- `piarun.contracts`: settings of results schema 1 to the model and back.
- Changes to a decision record if the model gets a new idea.

## Tests

- Round trip of the synthetic reports of ticket 82, now without carried fields for these settings.
- A missing setting and a refused request can be told apart.

## Acceptance

- All settings that the 769 rule files name can be reached.
- No difference in the round trip.

## Inherited lines

None.

## Rollback

Revert the commit; the carried fields come back.

## Comments

2026-12-26: done.

- `Setting` has a place, a path and a value. `Inventory.look_up` gives the value, or "absent" with the gaps that could hide it.
- `Inventory.tree` shows resources and settings as objects in objects, without copies. Rules follow their paths there. `names` of a place or resource is its path.
- Synthetic reports of AWS, Azure and Google Cloud: nothing of the inventory is only carried any more, and there is still no difference in the round trip.
- Each path of the 769 rule files was tried in a small report and can be reached.
- A setting whose path leads through a resource exists too: a group of resources can have members without a name, ID or ARN.
