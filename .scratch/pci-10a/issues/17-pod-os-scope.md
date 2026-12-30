# PCI-10A.17 — Assess workloads that do not declare an operating system

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.07](07-workloads.md). The owner approved the coverage change below on 2026-12-30.
Charter: [PCI programme charter](../../pci-programme/spec.md). Source: independent audit of `ffa7d4527`, finding K8S-02 (High).

## Problem

`spec.os.name` is optional in a Pod. When it is absent, `WorkloadRule._result` in
[workload_rule.py](../../../piarun/rules/kubernetes/workload_rule.py) returns unknown with `WorkloadOSUnavailable` before it reads the
setting. This affects WI-02, WI-03, WI-04 and WI-07 to WI-15.

The audit assessed one synthetic Pod that violates all twelve controls. Without the field all twelve were incomplete. With the field all
twelve were flagged. A privileged container is therefore not reported if its author left out an optional field. This contradicts the
[decision contract](../coverage-v1.md#decision-contract), under which an observed violation remains flagged.

The [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/) checks in Kubernetes v1.37.4 do not
exempt a Pod without a declared OS. The checks that have an OS exemption apply it only to an explicit `windows`.

## Owner decision

The [coverage matrix](../coverage-v1.md#workload-isolation) currently makes an unresolved OS unknown for these controls. The owner approved this
rule instead (2026-12-30):

| Observed `spec.os.name` | Linux controls | WI-04 |
|---|---|---|
| Absent on complete evidence | Assess the setting | Assess the setting |
| `linux` | Assess the setting | Not applicable |
| `windows` | Not applicable | Assess the setting |
| Malformed, another value, or an incomplete projection | Unknown | Unknown |

Consequence: a Windows Pod that does not declare its OS is assessed by the Linux controls. Declaring `windows` resolves it.

## Scope

- Apply the table in the shared OS check, not in each control.
- State in the evidence that the OS was not declared, so that a reader can tell this case from an observed `linux`.
- Revise the affected coverage rows and the policy revision shown in workload evidence. Share one coverage revision with
  [PCI-10A.19](19-constrained-impersonation.md) if both land together.

## Out of scope

- Version checks that hide an explicit violation (audit finding K8S-06). WI-10 and WI-14 stay unknown on unsupported versions.
- Inferring the OS from node selectors, tolerations, images or nodes.
- New permissions or projected fields, inherited implementation reuse, live assessments and integration into `main`.

## Acceptance criteria and required tests

- For each of the twelve controls, with an absent OS: a violating setting is flagged and a compliant setting is secure.
- Explicit `linux` and `windows` keep their present results for every control.
- `os` without a name, a non-string name, an unknown name and an incomplete projection are unknown.
- One Pod without a declared OS that violates all twelve controls has twelve flagged findings on server versions 1.36 and 1.37.
- Pod and controller-template subjects, and regular, init and ephemeral containers, are covered.
- Fixtures no longer declare an OS by default. A test that needs one says so.
- Rule IDs, severities, subject identities and permissions do not change.

## Definition of done

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and the [execution plan](../execution-plan.md). Record changed files, sources,
provenance, test commands and results, residual gaps and the commit SHA. Mark done only with evidence.

## Compatibility and rollback

Results change from unknown to flagged or secure. No production report or exception uses these rules yet. Revert the commit to roll back.

## Acceptance evidence — 2026-12-30

Implementation `c8aea520f` (full SHA in progress). Shared checks, environment and provenance: [progress](../progress.md#2026-12-30--pci-10a17-19).

| Criterion | Result |
|---|---|
| Absent OS, twelve controls, violating and compliant | Passed on 1.36 and 1.37. Eleven single settings and one sysctl each flag only their own controls. |
| Explicit `linux` and `windows` | Passed. Results of every control are unchanged. |
| `os` without a name, wrong type, unknown name, incomplete projection | Passed. All unknown for all twelve controls. |
| One Pod with twelve flagged findings on 1.36 and 1.37 | Passed, in one run of all workload rules. |
| Pods, controller templates, regular, init and ephemeral containers | Passed for six subject kinds and all twelve controls. |
| Fixtures declare no OS by default | Passed. Tests that need one name it. Three fixtures used a missing OS as unknown evidence and now declare an unrecognised name. |
| IDs, severities, identities, permissions | Unchanged. |

The evidence carries the declared name or the word `NotDeclared`. A word is needed, because a saved schema 1 report shows an absent value as
`null`. The policy revision in workload evidence is `workload-v1.2`. Residual gap: a Windows workload without a declared OS is assessed by the
Linux controls, as the owner decided.
