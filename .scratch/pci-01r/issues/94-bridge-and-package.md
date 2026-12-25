# 94 — Bridge, option and package

Status: needs-triage
Phase: PCI-04. Size: M. Blocked by: [93](93-engine.md). Session: any; the bridge belongs to the old side.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A user can select the new engine; without the option nothing changes.

## Scope

- `ScoutSuite/bridge/`: collected data to the model, findings to results schema 1, over `piarun.contracts`.
- The option of decision B. The name of the engine stands in the run parameters of the report.
- `piarun` becomes part of the wheel and the source distribution, with notices and the checks of installed packages.
- A gap that the bridge does not know makes the service incomplete.

## Tests

- Without the option: reports equal byte for byte, apart from times.
- With the option: schema, exports, exceptions, `--update`, saved reports in both formats.
- Installed wheel on Linux and Windows; import boundaries.

## Acceptance

- Existing options, exit codes and files are unchanged.
- Every known kind of gap arrives in the finding.

## Inherited lines

The bridge is new code on the old side and counts 0.

## Rollback

Remove the option; the bridge has no other user.
