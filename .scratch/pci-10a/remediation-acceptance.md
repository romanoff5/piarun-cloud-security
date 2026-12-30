# PCI-10A.20–30 combined acceptance

**Ready for independent follow-up by Claude Opus.** All eleven isolated remediation tickets passed. The
[independent review matrix](remediation-review.md) records ten confirmed findings and one partially confirmed finding, K8S-06.
The [programme charter](../pci-programme/spec.md) governs provenance, compatibility and independent verification. Production integration
remains gated by [Ticket 49](../pci-01r/issues/49-aws-gate.md), an approved projector, and the separate switch decision.

## Ticket results and local commits

The branch started at `4502d9ac70c75eaa91496f1920f1521f3df017ba`. The unchanged handover drafts and review were committed before
implementation in `12eaaa2d52ea6c9a6629448d7266f96406d33d60`. The original audit artifact fingerprint matches the review record.

| Ticket | Verified result | New tests | Local commit |
|---|---|---:|---|
| [.30](issues/30-condition-tests.md#acceptance-evidence) | All eight assessment mutations detected | 84 | `d54ae84d470aa50a0d3307f2ab82619d2e63fa1b` |
| [.21](issues/21-violation-before-version.md#acceptance-evidence) | Explicit violations retained and two default-version ranges verified | 29 | `b1e43d012c9db6337a329d3a329fa2eca3902c8d`, `bc4e38bd94bee4f7049c93fe977f90ff91a5194b` |
| [.22](issues/22-shared-access-mode.md#acceptance-evidence) | Broader access modes remain flagged without CSI attestation | 14 | `a184fb43a12bf94fc8a1b2be7677ca50f7e94c20` |
| [.23](issues/23-administrative-in-effect.md#acceptance-evidence) | Administrative grants combine compatible rules and preserve binding scope | 27 | `a484c5f850d57d17a227e7ac0db91c7afd67726f` |
| [.24](issues/24-broad-identities.md#acceptance-evidence) | Exact broad principals and opt-in bootstrap approvals | 15 | `049debea93bf656e14939c4795097c9f1fbd3194` |
| [.26](issues/26-unregistered-load-balancers.md#acceptance-evidence) | Service override, class default and open IPv4/IPv6 declarations | 6 | `113532366b9eb8ff18ceaa1273bebc3cc5746f43` |
| [.20](issues/20-label-coverage.md#acceptance-evidence) | Covered absence and uncovered labels distinguished through assessment | 21 | `19ead9d6373cae86800c8c62bc43e06b05d454da` |
| [.28](issues/28-workload-approvals.md#acceptance-evidence) | Exact approvals for five controls and verified controller-template matches | 18 | `970cc77169cff6630b8855923f5a3ada24e0e51f` |
| [.27](issues/27-request-retry.md#acceptance-evidence) | Every approved read has one bounded retry policy, including at the wire boundary | 42 | `709700dc2ac3e989e86418d202f17d3ca1c8b3a8`, `0f479528939199c12b47e4b73fef75dcb7a04866` |
| [.25](issues/25-exception-identity.md#acceptance-evidence) | Instance- and violation-scoped candidate exceptions across seven domains | 10 | `d8b3d000ade758b5918df9b8988392862b6c80f1` |
| [.29](issues/29-compact-evidence.md#acceptance-evidence) | Lossless indexed evidence, strict readback and smaller payload | 17 | `d5d5c95939d09dc719e3d34735ae2b86040dbd32` |

K8S-06 was partly resolved for explicit ID-03 mounts with a named ServiceAccount. SC-03 interprets an omitted selector through
verified version-specific defaults. The original issue remains confirmed for the explicit declarations that previously depended on
server-version visibility. For .23, compatible targets and binding scopes are required. For .25, CL-01 retains the version when it is
the observed violation. The four recorded owner decisions were implemented.

## Combined verification

| Check | Result |
|---|---|
| Guarded offline suite | **1,195 passed**, 283 above the reproduced 912 test handover and 496 above the accepted 699 checkpoint. No skips, xfails or pytest warnings. Existing assertions were adjusted only where an approved decision changed, or to isolate the report candidate fixture. |
| Coverage and evidence | All 47 rule IDs still evaluated across seven domains. Regression cases cover known violations, unknown evidence, accepted policy inputs, and scope. JSON-in-JavaScript and SQLite candidate round trips preserve item identity, evidence and outcomes. Historical and v1 candidate cases pass. |
| Least privilege | All 24 approved grants remain in the RBAC matrix, with 21 scoped list resources and ten exact non-resource GET paths. The manifest is unchanged. P11 and P22 projection metadata now identifies label coverage, and P22 includes the controlling owner reference for exact approvals. |
| Quality and provenance | Architecture ratchet passed for 1,798 files. The scoped import check passed for 59 Kubernetes source files, and the ledger verified 772 governed files and 126 entries. Added Python lines satisfy the 127-character limit. The author worked from independent Piarun code, the audit report, approved tickets and upstream documentation. The original audit probes were excluded. |
| Dependency isolation | Python 3.14.4, SDK 37.0.3 and pytest 9.2.0. All 27 installed SDK distribution versions matched the reviewed matrix. `pip check` passed. The guarded suite rejects ScoutSuite and AWS adapter imports. The wheel smoke also rejects Azure and GCP adapter imports. |
| Browser and private wheel | Chromium 153.0.8010.12 rendered escaped evidence after both codecs with no browser requests. The private 124-entry wheel built and installed offline using setuptools 84.2.1, then passed its import and report smoke checks. Byte compilation remained disabled by the check. |

The full regression selection matches the [accepted baseline](progress.md#2026-12-30--pci-10a1416-independent-readiness). With pytest
plugin autoload disabled, run `python -B -` with the import guard and invoke `pytest.main` using `-q --tb=short -p no:cacheprovider`,
`tests/test_pci_10a_*.py`, the `parts`, `model`, `evidence`, `exceptions`, `mapping_fields`, `mapping_changes` and `ledger` contract
tests, and `tests/test_offline.py`. `conftest.py` installs the network and credential guard. The architecture and ledger checks used
`tools/architecture_ratchet.py check` and `tools/pci_ledger.py`. The scoped import check applied `tools.pci_boundaries.problems` to
the provider and rule packages. The [browser](verify-reporting-browser.py) and [wheel](verify-reporting-package.py) scripts preserve the
private test composition. Live assessment credentials and production reports were outside this verification.

## Report measurements and review limits

The comparable 6,000-Pod and 80-policy fixture retained all 174,085 assessment items. The inline candidate encoded **84.07 MiB**
in 4.51 s and read it in 11.93 s. The indexed candidate encoded **32.99 MiB** in 5.15 s and read it in 7.89 s. This is a 61% size
reduction against the repeated inline measurement and below the 45 MB reference. The originally accepted payload was 82.36 MiB.
The expanded fixture retained all 383,575 items in **51.90 MiB**, with 15.27 s write and 16.78 s read. These single-run timings are
indicative and do not establish a production budget. [Fixture details and timings](issues/29-compact-evidence.md#acceptance-evidence).

The production projector still needs explicit trust and completeness evidence. A Pod owner reference is a Kubernetes declaration.
Controller-based approval also requires the same namespace and UID, complete collection, and a matching template setting.
Production exception dispatch must enforce the keyed candidate behavior before activation. The 51.90 MiB expanded case needs production
storage and viewer budget verification. The canonical inherited-expression comparison, cross-provider release checks, and licensing
decisions remain in the later integration scope.

The remediation is committed on local `ticket-58`. The GitHub branch still points to `ffa7d452747d3069326b88bff733dac753c8dc24`.
The AWS workstream and production adapter activation are outside these changes. Roll back by reverting the affected local ticket commit
and any dependent candidate changes. The original audit and validated specifications remain available for independent follow-up.
