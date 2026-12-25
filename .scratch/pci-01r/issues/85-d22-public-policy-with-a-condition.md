# 85 — D-22: a public resource policy with a condition counts as restricted

Status: done
Phase: PCI-02A. Size: S. Blocked by: [84](84-d21-public-policy-with-a-conditional-deny.md).
Approval: the owner, 2026-12-25 (E-30).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

An Allow for everyone with a condition that limits nobody, such as "only with TLS", is reported as public.

## Scope

- `allows_everyone` in `ScoutSuite/providers/aws/resources/public_policy.py` uses the definition of [ticket 76](76-d20-public-statements-with-a-condition.md): only a fixed network, organization, account
  or caller limits an Allow. A condition that cannot be read gives "unknown".
- Affected rules: `opensearch-domain-open-to-everyone` (danger) and `apigateway-api-without-authorization` (warning).
- Not in scope: X-20 and X-21, and the rules for other services, which have their own conditions.

## Tests

- `tests/test_pci02a_policy_denials.py`: 10 of its 49 tests failed with the code of ticket 84.

## Acceptance

- X-22 is marked as repaired; the limits in the notes of both services are corrected.
- Limit: a condition that is not in the definition, for example on the time or on multi-factor sign-in, does not count as a limit, so such a policy is flagged.

## Rollback

Revert the commit; nothing else depends on it.
