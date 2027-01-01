# PCI-10A.31 — Accept what the API accepts, and check the policy version against the server

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: S.
Dependencies: [PCI-10A.07](07-workloads.md), [PCI-10A.09](09-network.md), [PCI-10A.11](11-storage.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). It blocks integration on a false secure result, whatever its severity label.
Source: independent audit of `ffa7d4527`, findings K8S-16 to K8S-27. They had neither a ticket nor a disposition.
Approval: the owner's task of 2027-01-01, which asks for the remaining approved rule evaluation and the reconciliation of defects.

## Problem and correction

| Finding | Before | After | Source, Kubernetes v1.37.4 |
|---|---|---|---|
| K8S-23, WI-13 | A 1.37 profile calls a sysctl **secure** that an observed 1.36 server does not know as safe | Unknown, `SysctlPolicyVersionUnverified`. Also if the version was not read. A name outside the policy stays flagged | [Pod Security Standards](https://v1-37.docs.kubernetes.io/docs/concepts/security/pod-security-standards/) |
| K8S-16, NET-03, 04, 05 | A repeated policy type, or rules of an undeclared direction, make the policy unknown | A type may repeat; rules of an undeclared direction have no effect. Three types stay invalid | [validation](https://github.com/kubernetes/kubernetes/blob/v1.37.4/pkg/apis/networking/validation/validation.go#L172-L183) |
| K8S-17, SC-01, SC-03, NET-02 | Each part of a Secret name may have 63 characters | Only the whole name is limited, to 253 | [validation](https://github.com/kubernetes/kubernetes/blob/v1.37.4/staging/src/k8s.io/apimachinery/pkg/util/validation/validation.go#L190-L207) |
| K8S-25, WH-02 | `index.docker.io` is another origin than `docker.io` | The same origin. WH-01 keeps the declared name in its evidence. A policy must name `docker.io` | [reference v0.6.0](https://github.com/distribution/reference/blob/v0.6.0/normalize.go#L143-L145) |
| K8S-21, sign-in | An origin such as `https://[v1.a:b]` raises an error that quotes the host | The fixed `invalid_target` message | Fixed diagnostics of [PCI-10A.03](03-auth.md) |

No new permission, request or rule ID. Rollback: revert the commit.

## The other findings

| Finding | Disposition |
|---|---|
| K8S-18, host-only Ingress rule | No defect. The API [leaves it to the controller](https://github.com/kubernetes/kubernetes/blob/v1.37.4/staging/src/k8s.io/api/networking/v1/types.go#L425-L431) where such traffic goes, so "unknown" is right |
| K8S-19, a port range such as 1–65534 is not broad | Open, a choice of the owner: from which width a range counts as broad |
| K8S-20, no upper bound for requests and limits | Open, a choice of the owner: the bounds |
| K8S-22, one identity has the list grants that the scanner does not use itself | Open. Belongs to the design of the projector: one role for the scanner, one for the projector |
| K8S-24, image tag and the name of an invalid item are not projected | Open. Extends the projection, so it follows the projector |
| K8S-26, repeated code between the domains | Accepted. Revisit when controls are added |
| K8S-27, documentation differences | Corrected in [spec.md](../spec.md) |

## Acceptance evidence

- [28 tests](../../../tests/test_pci_10a_valid_declarations.py) with expectations written by hand from the sources above. Before the correction 14
  of them failed, at least one for each of the five findings; after it all pass.
- The guarded selection of the [remediation record](../remediation-acceptance.md#combined-verification) passes with 1,223 tests: the 1,195 from
  before without a change, and the 28 new ones. Python 3.14.4, SDK 37.0.3, and the other versions from `constraints/combined-py314.txt`.
- The architecture ratchet, the import boundaries, the ledger and flake8 pass.
- Independent review of this correction is pending and belongs to [PCI-10A.15](15-review.md). Its author also wrote the
  [follow-up review](../followup-review.md) of tickets 20 to 30, but not those tickets.
