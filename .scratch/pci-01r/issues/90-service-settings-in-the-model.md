# 90 — Settings of a service in the model

Status: ready-for-agent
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
