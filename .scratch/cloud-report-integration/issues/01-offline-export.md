# PCRI-01.01 — Versioned offline export
Status: done
Depends on: none (respect active PCI boundaries).
Spec: [sender](../spec.md) and [contract](../contract-v1.md).

Implement saved-results adapter, strict v1 mapping/validation, safe redaction and atomic private-file creation. Expose explicit CLI format/preview. Preserve CLI and offline behaviour; no network, provider calls or data invention. Test synthetic and negative cases, including all completeness/identity/limits cases. Record source/provenance and exact tests. Deliver fixture and export docs.

## Comments

2026-12-26: `scout-report export-security-report`, code in `piarun/report/security_report/`. Tests in `tests/contract/test_security_report_*.py`, and every synthetic account in `test_mapping_accounts.py`.
