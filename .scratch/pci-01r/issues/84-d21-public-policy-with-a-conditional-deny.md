# 84 — D-21: a public resource policy with a conditional Deny counts as restricted

Status: done
Phase: PCI-02A. Size: S. Blocked by: nothing.
Approval: the owner, 2026-12-25 (E-29).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A policy that lets everyone in is reported as public, also when a Deny with a condition takes back only a part, such as connections without TLS.

## Scope

- `allows_everyone` in `ScoutSuite/providers/aws/resources/public_policy.py`: a Deny counts as a limit only if its condition limits the caller or its network. The definition exists since
  [ticket 76](76-d20-public-statements-with-a-condition.md) in `core/statement_limits.py`. A Deny that cannot be judged gives "unknown", not "restricted".
- A list of principals that contains `*` beside others counts as everyone.
- Affected rules: `opensearch-domain-open-to-everyone` (danger) and `apigateway-api-without-authorization` (warning).
- Not in scope: X-20 and X-21.

## Tests

- Allow for everyone alone, with a Deny without TLS, with a Deny for other networks or organizations, with an unknown condition; a mixed list of principals.
- The first two are flagged, the third is not, the fourth is unknown. Each new test fails with the former code.

## Acceptance

- X-19 is marked as repaired; the limit in [P6E_API_GATEWAY.md](../../../docs/modernization/P6E_API_GATEWAY.md) is corrected.

- Done on 2026-12-25. A Deny closes a policy only if all its conditions spare fixed callers and it names the actions and resources of the Allow. If one condition is met by few callers, such as
  "without TLS" or one blocked network, the policy stays open. Everything else is unknown.
- `tests/test_p6e_api_gateway.py` expected that blocking one network makes an API restricted. That contradicts the documentation of AWS; the test now expects "open".
- Left out: an **Allow** with a condition still counts as limited, whatever the condition says (X-22).

## Rollback

Revert the commit; nothing else depends on it.
