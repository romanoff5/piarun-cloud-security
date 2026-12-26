# 62 — Decide on the accepted azure-identity advisory before 2027-03-31

Status: done
Phase: independent of the phases. Size: S. Blocked by: nothing. **Deadline: 2027-03-31.**
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The accepted advisory CVE-2024-35255 in `azure-identity` ends with a decision and not with a silent extension.

## Facts

- The exception is recorded in the dependency gate with its end date. From the next day that gate fails. **Nobody extends the date without a decision of the owner.**
- Azure is a strategic future provider, but PCI-09A will hardly be finished by then.

## Options

1. Update only `azure-identity` and what it needs, with the offline Azure tests. This is a small exception to the deferral. Recommended.
2. Make the Azure packages optional, so that only Azure users have them. Needs PCI-08.
3. Extend the exception with a new reason and date.

## Acceptance

- The decision is in the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md), and the dependency gate passes for that reason.

## Result (2026-12-26)

Option 1, by decision of the owner (E-56): `azure-identity` 1.27.1 instead of 1.5.0, and `msal-extensions` 1.3.1 instead of 0.3.1, which it needs. The fixed version is 1.16.1; 1.27.1 is the maintained one. `portalocker` is no longer needed.

- **Threat:** a race condition. A user with few rights on the computer that scans could read data of the sign-in that they must not see ([advisory](https://github.com/advisories/GHSA-m5vv-6r4h-3vj9)). Only Azure scans use the library.
- **Checks:** all six ways to sign in, with the real classes of both versions and made-up answers without a network: same credentials and same number of requests. The offline tests of Azure, Google Cloud and the reports. The exception in the advisory gate is
  removed, and the gate passes.
- **Not checked:** a sign-in to a real Azure account.
- **For ticket 50:** `UsernamePasswordCredential` (option `--user-account`) is deprecated by Microsoft, because it cannot do multi-factor authentication. It still works.
- **Rollback:** revert the commit; the exception comes back with it.
