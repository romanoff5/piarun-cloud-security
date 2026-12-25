# 75 — D-19: old TLS policies of Classic Load Balancers are not found

Status: done
Phase: PCI-02A. Size: S. Blocked by: [70](70-d17-large-report-does-not-open.md).
Approval: the owner's decision of 2026-12-25 on X-10, see [E-27](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Three causes hid policies that permit old TLS versions at the level "danger":

1. A policy name was read once, although every load balancer has its own policies.
2. The memory of names covered all Regions, so a name from one Region was skipped in all others.
3. For a policy that refers to a predefined one of AWS, the verdict was overwritten with the name of that policy. The rule never flagged these, which is the usual case. Found while repairing X-10.

## Scope

- Every load balancer is asked for the policies of its listeners. The permission is the same; there are more requests.
- Policies with equal name and content stay one item with the former ID and list their `load_balancers`. Only different policies with one name get new IDs, so that an old exception cannot hide the wrong one.
- New field `reference_policy_name`; `reference_security_policy` is always the verdict. An older report is judged correctly by `--local`.

- The page of this finding was empty, also before: it now lists every flagged policy with its load balancers.

## Tests

- `tests/test_pci02a_classic_policies.py`; the case in `tests/contract/cases/edge.py` has no exception any more.

## Acceptance

- A test for all rule groups finds evidence that says "insecure" while the rule flags nothing. It would have found cause 3.

## Rollback

Revert the commit; nothing else depends on it.
