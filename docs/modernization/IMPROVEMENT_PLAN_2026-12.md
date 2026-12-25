# Improvement plan (proposed 2026-12-24)

Status: **first batch implemented locally on 2026-12-25** (P6-A, step 1 of P6-B, steps 1-2 of P6-C).
Second batch, same day: steps 2-3 of P6-B and step 3 of P6-C. The rest is a proposal.
Evidence is in [MODERNIZATION_PROGRESS.md](../../MODERNIZATION_PROGRESS.md). Baseline: `master` at `f3d94e7a`, Offline CI green on that commit.
It continues [ROADMAP.md](ROADMAP.md) (M01-M11) and the P0-P5 batches. The rules in [AGENTS.md](../../AGENTS.md) still
apply: offline validation, read-only collection, UNKNOWN never becomes PASS, no upstream PRs.

## Where the project stood at the baseline

| Area | Measured state |
| --- | --- |
| Upstream | 698 commits ahead of `upstream/master`, 0 behind; 3 non-merge commits exist only on `upstream/develop` |
| AWS rules | 282 finding files; 243 enabled in the default ruleset |
| Rule tests | 78 enabled rules are not named in any test or fixture case; 38 of them are danger-level |
| Rule evidence | 105 enabled rules have no evidence policy, so they lack the secure/insecure/unknown contract |
| Finding text | 99 AWS finding files have no remediation; 64 have no references |
| CIS 7.1.0 | Of 94 controls: 30 candidate mappings, 13 partial, 8 not implemented, 43 manual |
| Last lab scan | 115 of 124 coverage rows DENIED; IAM graph and attack paths UNKNOWN |
| CI | 4 jobs (Ubuntu/Windows, Python 3.11/3.14); no dependency advisory gate |

The rule counts come from searching for rule names in tests, fixture cases and `rule_evidence.py`. They show where to look;
they do not prove that a rule is wrong or that it has no indirect coverage.

## Order of work

| ID | Priority / size | Deliverable | Depends on |
| --- | --- | --- | --- |
| P6-A | P0 / M | Patched dependencies and viewer libraries, plus an advisory gate | - |
| P6-B | P0 / L | Behavioural tests, then evidence policies, for untested rules | - |
| P6-C | P1 / M | Versioned least-privilege AWS policy and a permission preflight | - |
| P6-D | P1 / M | Attack paths that end at sensitive data, not only at admin | P6-B for the IAM rules |
| P6-E | P2 / L | CIS gaps and missing AWS services | P6-B, P6-C |
| P6-F | P2 / M | Machine-readable export and scan-to-scan comparison | - |
| P6-G | P2 / S | Repository, CI and documentation upkeep | - |

### P6-A - Dependencies and report viewer (done 2026-12-25)

**Viewer libraries.** `includes.zip` ships jQuery 3.3.1, Handlebars 3.0.0 and Bootstrap 4.2.1.

- Threat: a report renders attacker-influenced values such as resource names, tags and policies. These versions have
  published XSS or prototype-pollution advisories (jQuery CVE-2020-11022/11023, Handlebars CVE-2019-19919 and
  CVE-2021-23369, Bootstrap CVE-2019-8331).
- Impact: script running inside a confidential assessment report. The existing sanitizer and XSS gate reduce this risk;
  no working exploit was demonstrated.
- Fix: jQuery >= 3.5, Handlebars >= 4.7.10, Bootstrap >= 4.3.1, rebuilt from a manifest with hashes and licenses.
  Handlebars 3 to 4 is a major upgrade that restricts prototype access, so every provider template needs a render check.

**Python pins** (`pip-audit` against all four constraint sets, 2026-12-24):

| Package | Scope | Advisory | Action |
| --- | --- | --- | --- |
| setuptools 80.9.0 | all sets and build | CVE-2026-59890, GHSA-xmj3-9gf7-h52w | Move to >= 84.1.0; also update `pyproject.toml` and `docker/Dockerfile-base` |
| oauthlib 4.0.0 | combined | CVE-2026-49272 | Move to 4.0.1 |
| azure-identity 1.5.0 | combined | CVE-2024-35255 | Needs >= 1.16.1; blocked by the Azure deferral, see decision 1 |
| sqlitedict 2.1.0 | all sets | CVE-2024-35515, no fix | Reads already use the data-only decoder; also store JSON instead of pickle, keeping old reports readable |

Also replace `eval()` in `tools/process_raw_response.py:66,72` with `ast.literal_eval`. It runs pasted API output as code.

Also moved to patched versions: pip and wheel. The advisory check is its own workflow, `advisories.yml`, because the
offline CI jobs must not depend on a live service.

Done when: an advisory check runs in CI and fails on any new advisory without a dated, justified exception; XSS, SQLite and browser gates pass for all three provider templates.

### P6-B - Trustworthy rules

1. Test the 38 danger-level rules first. Largest risks: public S3/SNS/SQS/SES policies, public AMIs and EBS/RDS
   snapshots, root account usage and keys, IAM full privileges, CloudTrail disabled. **Done 2026-12-25**; it exposed seven
   rules that could not report correctly and a policy format that hid public access. All are fixed.
   Limits confirmed or read in the rules but not changed, because each changes what a rule means:
   - `redshift-security-group-whitelists-all` checks `0.0.0.0/0` but not `::/0`.
   - The cross-account check recognises only the `arn:aws:iam` partition, not GovCloud or China.
   - `s3-bucket-world-policy-arg` skips every statement that has a `Condition`, even a weak one such as TLS-only. The
     separate S3 exposure check uses the public-policy status that AWS reports.
   - `route53-domain-transferlock-not-authorized` decides from the domain suffix only.
2. Test the remaining 44 (the first estimate was 40). **Done 2026-12-25**; six more detection defects fixed. Limits left as is:
   - `vpc-routing-tables-with-peering` cannot fire, because route tables are not collected. It now reports `unknown` when a
     peering connection exists. Collecting route tables belongs to P6-E.
   - `iam-managed-policy-no-attachments` cannot fire in a scan: only attached policies are collected. Collecting all of them
     would make the other policy rules flag unattached policies.
   - The ICMP rule does not cover ICMPv6, and the CloudFront origin rule accepts TLS 1.1.
   - `ec2-unused-security-group` flags every group, and `iam-ec2-role-without-instances` every EC2 role, if the matching
     network interface or instance listing failed.
3. Add evidence policies to the 105 rules without one. **Done 2026-12-25**; see [RULE_EVIDENCE.md](RULE_EVIDENCE.md).
4. Write the missing remediation text. **Done 2026-12-25** for all 82 enabled rules without one; a gate keeps it complete.

Done when: every enabled rule has vulnerable, secure, absent and collection-error cases; a gate fails if a new enabled rule
has none; the untested list in `tests/data/rule-fixtures.json` also counts tests outside the fixture harness.

### P6-C - Permissions and preflight

Most of the last lab report was DENIED, and the repository contains no versioned scanner policy.

**All three steps done 2026-12-25**: see [docs/aws-policy](../aws-policy/README.md). Not yet tried against a live account.

1. Generate the minimal policy from the API operations the collectors really call. Use upstream commit `2313966b2`
   as a reference, not as the source of truth, because this fork calls many more services.
2. Add a drift test: a new SDK call without a policy entry fails CI.
3. Add an opt-in preflight that lists denied services before a long scan. It must only call read APIs already in the policy.

Done when: the policy contains no write or secret-value actions and the report names the missing action for DENIED rows.

### P6-D - Attack paths to data (done 2026-12-25)

See [P6D_DATA_PATHS.md](P6D_DATA_PATHS.md). `kms:Decrypt` alone is reported as supporting access, not as a target.

P5-D only targets admin-like roles. The documented CloudGoat `AmazonS3FullAccess` case is a known false negative.

1. Classify non-admin sensitive targets: broad S3, Secrets Manager, KMS decrypt, SSM parameters, RDS snapshots.
2. Resolve AWS-managed policy documents from collected evidence; stay UNKNOWN when the document is missing.
3. Convert the CloudGoat regression from "known gap" to a positive case.

Done when: positive, explicit-Deny, condition and denied-API cases pass, and results are still labelled POTENTIAL.

### P6-E - Coverage

- CIS 7.1.0: work through the 13 partial and 8 unimplemented controls. Start with remote-admin exposure over IPv4 and IPv6
  (6.2-6.4), VPC flow logs and S3 object logging (4.7-4.9), and all-region Access Analyzer coverage.
- Close quality-gate gap A-39: `iam-no-support-role` exists but is disabled in the default ruleset.
- Services with no public collector, in suggested order: API Gateway, Cognito, OpenSearch, DocumentDB, Step Functions,
  EventBridge, Kinesis/MSK, SageMaker. Cognito and DocumentDB currently exist only as optional private imports.
- Each service is one slice: permissions, pagination, normalization, rules, template, tests, documentation.

### P6-F - Using the results (done 2026-12-25)

See [report-tools.md](../report-tools.md). Both SARIF and OCSF are available, so decision 3 below no longer blocks anything.
The SARIF output was not validated against the official JSON schema.

1. Export findings to CSV/JSON Lines and to SARIF or OCSF, carrying confidence and UNKNOWN status.
2. Compare two reports: new, resolved, changed and *no longer assessable* findings. The last one must never show as resolved.
   Build on the existing evidence snapshots and scan history.
3. Keep exports local; they contain confidential identifiers.

### P6-G - Upkeep

- CI runs twice for the same commit when a branch has a PR. This is intentional (see [M02_B_CI.md](M02_B_CI.md)); no change.
- Split `core/rule_evidence.py` (1,725 lines) by service, with no behaviour change.
- 58 remote branches are not ancestors of `master`. Check each one for unique work, then delete with owner approval.
- Bug: the three `scripts/*.ps1` default to `Documents\Security Tools\...`, which does not exist here; the folder is `SecurityTools`.
- `README.md` still shows upstream badges, contact and install links. Describe this fork's install and support scope.
- Fold `MODERNIZATION_PROGRESS.md` (1,205 lines) into a short current-status page plus an archive.

## Decisions for the owner

1. **Azure/GCP.** Keep deferred (then drop or clearly mark the affected Azure dependency), or fund M07. Suggested: make AWS
   the default install and Azure/GCP opt-in extras. This removes the vulnerable package from AWS users without a migration.
2. **Upstream `develop`.** `8f93db3c6` adds GCP rules and a dependency; skip it while GCP is deferred. `a5a1f5ee6` is a small
   report link fix to review.
3. **Export format.** SARIF suits code-scanning tools; OCSF suits SIEM and Security Hub style pipelines.

## Suggested next batch

P6-D (attack paths that end at sensitive data). Its prerequisite, tested IAM rules, is met. Step 4 of P6-B (missing remediation
text) is small and can go with it. Before that, try the AWS policy and `--preflight` on an account the owner approves.
