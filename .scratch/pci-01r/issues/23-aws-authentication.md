# 23 — AWS authentication

Status: needs-triage
Phase: PCI-05. Size: M. Blocked by: [22](22-provider-runtime.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-26](../../pci-05/spec.md) (E-47):** 80 of 106 lines are inherited. Where this ticket says otherwise, the plan applies, also for the way back.

## Goal

Credentials are obtained by independent code with the same options.

## Scope

- Every source that the command line offers today: profile, keys, session token, role, default chain.

## Tests

- Each source is mocked. No real credential store or metadata service is touched.

## Acceptance

- Same flags, same errors, same exit code 101.
- No credential value reaches logs or results.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.
