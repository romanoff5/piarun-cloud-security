# PCRI-01.02 — Opt-in mTLS sender
Status: done
Depends on: 01-offline-export.
Spec: [sender](../spec.md) and [contract](../contract-v1.md).

Implement explicit target-confirming send of exact validated file, correct TLS, receipt/limits, idempotency and safe errors. Test isolated local PKI in approved lane; no actual instance/provider or automatic sending. Preserve offline gate. Document safe operation, key handling, rotation and explicit retry.

## Comments

2026-12-26: `scout-report send-security-report`. Real TLS with a disposable authority is checked by `tools/verify_security_report_tls.py`, in the CI gate `sqlite_http` that has only a loopback interface.
