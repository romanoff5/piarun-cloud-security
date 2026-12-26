# PCRI-01.02 — Opt-in mTLS sender
Status: ready-for-agent
Depends on: 01-offline-export.
Spec: [sender](../spec.md) and [contract](../contract-v1.md).

Implement explicit target-confirming send of exact validated file, correct TLS, receipt/limits, idempotency and safe errors. Test isolated local PKI in approved lane; no actual instance/provider or automatic sending. Preserve offline gate. Document safe operation, key handling, rotation and explicit retry.
