# 116 — No support for old CIS versions

Status: claimed
Phase: PCI-06 for AWS, the others before their own phase. Size: S. Blocked by: [38](38-rulesets-profiles-filters.md), which does the AWS part.
Approval: owner, 2026-12-31 (E-91): "We do not need old deprecated CIS versions support at all", with the table below.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Current versions

As the owner named them on 2026-12-31. They were not compared with the site of CIS here. A rule or ruleset may name only these.

| Platform | Current benchmark | Related benchmarks |
|---|---|---|
| AWS | 7.1.0 | Compute 2.0.1, Database 2.1.1, Storage 1.0.1, End User Compute 1.2.0 |
| Microsoft Azure | 7.0.0 | Compute 2.0.1, Database 2.0.1, Storage 2.0.1, AI and ML 1.0.0 |
| Google Cloud | 5.0.1 | Container-Optimized OS 1.2.0 |
| Kubernetes | 2.1.0 | None |
| Amazon EKS | 2.1.0 | EKS Auto Mode 1.1.0 |
| Azure AKS | 2.1.0 | AKS Automatic 1.0.0 |
| Google GKE | 2.1.0 | GKE Autopilot 2.1.0 |

## What goes

| Provider | Rulesets | Numbers in rules |
|---|---|---|
| AWS, with ticket 38 | `cis-1.2.0` | 145 of the versions 1.0.0, 1.1.0 and 1.2.0, in 50 files |
| Azure | `cis-1.0.0`, `cis-1.1.0`, `cis-1.2.0` | 121 of the versions 1.0.0 to 2.0.0, in 80 files |
| Google Cloud | `cis-1.0.0`, `cis-1.1.0` | 106 of the foundations 1.0.0 and 1.1.0 and of GKE 1.0.0, in 85 files |
| Kubernetes | None | 47 of the same benchmarks and of Azure 1.2.0, in 32 files |

- No rule file goes. Each rule that was on in one of these rulesets is on in `default` too, or for AWS in `default` or `detailed`. For Google Cloud, the two rules about public buckets have another argument there and ask the same.
- **A scan with the name of such a ruleset ends with an error.** It does not silently use another one.
- The field `compliance` of a finding is empty. The OCSF export names the ruleset as the standard instead of a control.
- Saved reports keep what is written in them.

## Not in scope

New control numbers for the current versions. The partial profile for AWS 7.1.0 stays as it is. A mapping needs the current benchmarks, and the use of their numbers is an open question for the lawyer (Q-06).

## Tests

- No rule names an old version, and only these fields and files are gone: `tests/test_old_cis_versions.py`, `tests/test_m07_deferred_provider_preservation.py`.

## Rollback

Revert the commit.
