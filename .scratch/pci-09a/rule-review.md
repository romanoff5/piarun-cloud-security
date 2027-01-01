# PCI-09A isolated Azure rule review

The owner accepted the [collector review](collector-review.md) and authorized sequential independent authorship and offline validation of tickets 20–25 on local `ticket-50`. Collector baseline `11f103c6` and rule commit `72d0534c224d` are in `C:/Users/Dzmitry/Documents/piarun-cloud-security-ticket-50`.

## Rule coverage

| Ticket | Rules | Verified scope | Coverage boundary |
| --- | ---: | --- | --- |
| [20](issues/20-identity-network-rules.md) | 9 | Conditional Access and role assignment posture, NSG rule selectors and scope, and flow logs for the exact target | Effective privilege, PIM, credential posture, and actual network reachability remain unverified. |
| [21](issues/21-compute-storage-vault-rules.md) | 15 | VM encryption and Trusted Launch policy, storage exposure and recovery settings, and vault protection | Rules require applicable policy or SKU evidence where appropriate. Diagnostic delivery and secret contents remain outside coverage. |
| [22](issues/22-sql-rules.md) | 12 | Perimeter and TLS, TDE and Entra administrators, assessment configuration and effective audit settings | Classic assessment, legacy alert credentials, and diagnostic delivery remain collector gaps. |
| [23](issues/23-flexible-database-rules.md) | 18 | PostgreSQL and MySQL Flexible Server posture, effective configuration and pending restart, network, TLS, encryption and recovery | Historical Single Server behavior is retained on the legacy route. Diagnostic delivery remains a gap. |
| [24](issues/24-monitor-defender-rules.md) | 5 | Defender plan and assessment freshness, selected Activity Log events, and action group references | Diagnostic delivery, contacts and recipient payloads remain outside coverage. |
| [25](issues/25-appservice-rules.md) | 5 | HTTPS for sites and slots, FTP and SCM basic authentication, and explicitly selected workload posture | Runtime posture, site and SCM TLS, authentication settings that could expose sensitive material, and slot private endpoints remain unsupported. |

The isolated catalogue registers 28 rules without optional policies and 64 with all policy inputs supplied. Rules use the existing typed rule and Assessment Engine contracts. Guarded tests use expected resource identifiers, findings, and evidence, including absent, denied, incomplete and unsupported cases. Rules require observable evidence for a secure result. Bounded collection and read-only permissions are inherited from the accepted Azure collectors. This slice adds no API calls or credentials.

All 81 historical rule IDs remain available through the unchanged compatibility route. The [crosswalk](legacy-rules.md) records 11 equivalence candidates, 57 changed semantics and 13 retirement candidates. The new IDs are distinct. Parity, equivalence aliases, retirement and historical exception handling remain pending.

On 2027-01-01 the [coverage reconciliation](coverage.md#isolated-catalogue-at-the-2027-01-01-checkpoint) reproduced the
catalogue counts and verified complete titles, rationales, remediation and Microsoft references on all 64 entries. The
[historical crosswalk](legacy-rules.md#current-dispositions) now separates a verified alias, approved replacement behavior,
and remaining decisions. The prior GCP import failure and its local workaround are recorded in
[foundation environment evidence](foundation-environment.md#pkg_resources-restored-2026-12-31).

## Verification

- The independent writer used the [requirements handoff](rule-writer-requirements.md), approved operation receipts, and the typed Azure and Piarun contracts. The writer received no inherited rule or test sources. After delivery, the review compared the 64 new IDs and their rule text against the historical Azure set and found zero ID overlaps, exact normalized text matches or matching eight-word sequences. The service and test receipts are under [the provenance ledger](../../docs/pci/ledger/).
- Guarded Python 3.14.4 tests passed 33 tests and 189 subtests for the new rule modules, and 121 tests and 258 subtests in the combined Azure regression. One existing `dateutil` deprecation warning remains. The focused run used `python -B -m pytest -q -p no:cacheprovider --tb=short` on `tests/contract/test_azure_rule_*.py`, resolved to the six modules before invocation.
- The architecture ratchet passed on 1,757 files. The provenance ledger passed on 777 governed files and 123 entries. The inherited-lines check against `11f103c6` counted 50,003 inherited lines with zero problems. Import boundaries and parsing the 17 new production modules with Python 3.11 grammar passed.
- The GCP `ModuleNotFoundError: No module named 'pkg_resources'` remains a separate, previously reproduced baseline environment blocker. Full cross-provider acceptance is outstanding. Live validation and Actions were outside the approved scope.

## Boundary and rollback

[Ticket 26](issues/26-engine-evidence.md) is the next isolated work after authorization. It depends on legacy characterization, the collection runtime, and all six rule slices. It owns inventory mapping and bridge evidence. No adapter or rule profile switches here. Reverting `72d0534c224d` removes the isolated catalogue and its tests. There is no pushed or integration SHA. [Ticket 49](../pci-01r/issues/49-aws-gate.md) remains mandatory for formal parent acceptance and production integration.
