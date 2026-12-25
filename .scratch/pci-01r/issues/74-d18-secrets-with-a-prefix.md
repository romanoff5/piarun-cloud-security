# 74 — D-18: a secret with a prefixed name is not found

Status: done
Phase: PCI-02A. Size: S. Blocked by: [70](70-d17-large-report-does-not-open.md).
Approval: the owner's decision of 2026-12-25 on X-08, see [E-27](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The detector knew `password=...`, but not `DB_PASSWORD=...`, `masterUserPassword: ...` or `GITHUB_TOKEN=...`. A start script with such a line counted as clean at the level "danger".

## Scope

- A known name may follow a prefix with `_`, `-` or `.`, or a change to upper case. `OLDPWD` stays another name.
- References (Secrets Manager, Systems Manager, KMS) and switches such as `USE_TOKEN=true` are no secrets, with and without prefix.
- The detector is shared with Lambda, ECS and SageMaker; its version is `rc9-secret-detection-v2`.
- Not in scope: new names such as `DB_PASS`.

## Tests

- `tests/test_pci02a_prefixed_secrets.py`; the case in `tests/contract/cases/network.py` has no exception any more.

## Acceptance

- Every earlier detection remains, except references and switches. No secret value is in the results.

## Rollback

Revert the commit; nothing else depends on it.
