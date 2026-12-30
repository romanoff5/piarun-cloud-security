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

## Parallel Kubernetes work (E-64)

- This gate is independent of [ticket 58](58-kubernetes-evaluation.md): isolated PCI-10A planning, implementation and testing may proceed in parallel, and neither its progress nor its completion is a prerequisite for the AWS gate.
- Assess the AWS-only artefacts from a clean, recorded commit of `main` after ticket 48, without merging the KSPM work branch or adding its code, SDK, dependencies, plugins, entry points or data to the AWS-only distribution.
- A pass remains mandatory before integrating the new KSPM capability into `main` or switching its default adapter. It does not itself approve Kubernetes integration, acceptance, retirement or licensing autonomy.

## Parallel Azure work (PCI-09A-01)

- The AWS independence gate is independent of [PCI-09A](../../pci-09a/spec.md). On explicit owner assignment, isolated Azure work and offline testing may proceed on `ticket-50` before the gate.
- Assess the AWS-only artefacts from a clean, recorded commit of `main` after ticket 48. Exclude the Azure work branch, new Azure implementation, SDK/Graph dependencies, plugins, entry points and data.
- A pass remains mandatory for Azure integration into `main` and any default switch. Azure acceptance, retirement, live testing and licensing autonomy have separate approvals.

## Tests

- A planted inherited file, renamed and reformatted, is found in each artefact.
- A synthetic scan runs where `ScoutSuite` is not installed.

## Acceptance

- Pass or fail for each artefact, signed by a reviewer.
- The report says what the gate does not decide: repository, history, compatibility distribution, licensing autonomy.

## Rollback

Not applicable; the gate changes nothing.
