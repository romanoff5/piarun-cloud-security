# PCRI-01.03 — Sender acceptance and handover
Status: done
Depends on: 01-offline-export, 02-mtls-send.
Spec: [sender](../spec.md) and [contract](../contract-v1.md).

Run relevant architecture, provenance, provider, offline, package and report/CLI tests including Windows/Linux as available. Independently recheck contract and security boundaries. Publish synthetic fixture/hash and exact evidence, known limitations, and commands for later isolated joint acceptance; no deployment. Do not mix with other PCI work.

## Comments

2026-12-26: the sender side is done: [handover](../sender-handover.md), and checks and limits in [MODERNIZATION_PROGRESS.md](../../../MODERNIZATION_PROGRESS.md). Open: the joint test with the receiver, which the owner arranges.

2026-12-26, later: the owner had the joint test done. It passed after repairs in the receiver: [results](../sender-handover.md#joint-test-2026-12-26). The setup of a real installation is a separate decision of the owner.
