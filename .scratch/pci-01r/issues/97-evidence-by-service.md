# 97 — Evidence: one module for each service

Status: ready-for-agent
Phase: PCI-04. Size: L, one commit for each service. Blocked by: [96](96-evidence-walk.md). Session: any; own code of category P4.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A change of one rule touches the module of its service only.

## Scope

- P6-G, second part: about 120 classifiers move to modules by service. Moved, not rewritten.
- `finding_confidence.py`: the lists of names become a property of each rule.

## Tests

- After each service: rule cases, evidence tests and reports of this service.
- A check that each evidence policy has exactly one owner.

## Acceptance

- `rule_evidence.py` is gone or a list of modules. No new file above 200 lines.

## Inherited lines

None: own code.

## Rollback

Revert the commit of one service.

## Plan (2026-12-26, written before the code)

The new package is `ScoutSuite/core/evidence/`. It belongs to the old side, like the classifiers today.

| Module | Holds |
|---|---|
| One for each of the 31 services below | `POLICIES`: evidence policy and its classifier. `BOUND`: policies whose classifier depends on the rule file or its arguments. `AROUND`: policies that need the object around the value. `CLAIMS`: what a finding of a policy claims, if it is more careful than "observed configuration". `FACTS`: the fields that a report may show. Only what the service has |
| `states.py` | Helpers that several services use, as they are: `_classify_p2`, `_p3a_status`, `_classify_p3b`, `_p4a_state`, `_p5d_state`, `_secret_detection_status`. Four of them do nearly the same. Joining them would be rewriting, so they stay apart |
| `owners.py` | The list of the services, and the tables of all of them. A policy with two owners is an error |
| `policies.py` | `evidence_policy_of` and the policy `aws-observed-fields-v1`, which belongs to no service |
| `walk.py` | The walk of the inherited engine, until ticket 100 |

`ScoutSuite/core/rule_evidence.py` becomes the list of these modules. Every public name that it had goes on working.

**Services and number of policies:** accessanalyzer 2, acm 2, athena 2, awslambda 3, backup 5, bedrock 1, cloudtrail 3, cloudwatch 5, ec2 9, ecr 3, ecs 4, efs 1, eks 5, elb 1, elbv2 6, glue 2, guardduty 2, iam 16, identitycenter 4, inspector2 4, kms 1,
macie 5, networkfirewall 1, organizations 2, rds 13, s3 9, secretsmanager 4, securityhub 2, ssm 7, vpc 1, wafv2 3. A policy belongs to the service in the path of its rules. Two have rules of several services: `backup-workload-arn-evidence-v1` (EC2 and RDS) belongs to `backup`, whose records it reads, and
`p5d-cross-account-v1` (S3 and KMS) to `s3`, which has two of its three rules. `identitycenter-admin-managed-policy-v1` has no rule and moves with its service.

**Confidence.** The lists of names in `finding_confidence.py` become `CLAIMS` of the service that owns the policy. A rule names its policy, and so its claim. **No new field in rule files:** a copy of a shipped rule in the folder of a user would not have it, and a potential attack path would become a confirmed configuration with
high confidence, unless a table of names stayed as well. So files of users stay valid and mean the same. Rule files of Azure and Google Cloud have no evidence policy and need nothing.

**Order of the commits**

1. This plan. 2. Today's confidence as a test. 3. Preparation: package, owners, claims and fields; the shared function for Network Firewall and Bedrock is cut in two; the classifiers in `rule_evidence.py` are sorted by service, with a fixed line between two services, so that every later commit can be reverted alone.
4. One commit for each service, in alphabetical order. 5. Documents and ledger.

**Proof for each service:** the syntax trees of the functions before and after are equal (the only change: catalog files are one folder further away); the table of all policies leads to the same functions; recorded evidence of the rules, rule cases and reports of the service, with both engines. **At the end:** all of it for everything, the gate of ticket 95, and each service commit reverted alone in a disposable clone.
