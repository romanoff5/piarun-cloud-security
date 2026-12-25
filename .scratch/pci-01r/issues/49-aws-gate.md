# 49 — AWS Independence Gate

Status: needs-triage
Phase: AWS gate. Size: M. Blocked by: [48](48-two-distributions.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A decision, with evidence, whether the delivered AWS artefacts contain inherited implementation.

## Scope

- Build wheel, source distribution, image and two reports from one commit in a clean environment.
- A list of every file, also inside archives, each with its ledger entry or third-party notice.
- Comparison with the upstream reference as support; review of every hit and of a sample without hits.
- Licenses, advisories and notices.
- Boundaries of dependencies: declared, resolved and imported packages; no import, entry point, plugin or data file leads from `piarun` to an inherited or other-provider part.

## Tests

- A planted inherited file, renamed and reformatted, is found in each artefact.
- A synthetic scan runs where `ScoutSuite` is not installed.

## Acceptance

- Pass or fail for each artefact, signed by a reviewer.
- The report says what the gate does not decide: repository, history, compatibility distribution, licensing autonomy.

## Rollback

Not applicable; the gate changes nothing.
