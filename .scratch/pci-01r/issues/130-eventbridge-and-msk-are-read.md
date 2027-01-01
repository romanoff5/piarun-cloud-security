# 130 — AWS: EventBridge and MSK are read

Status: done
Phase: PCI-05, correction. Size: S. Blocked by: nothing. Started by the owner on 2027-01-01 (E-107).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Before and after

[X-128](../../../docs/pci/PCI-02/DISAGREEMENTS.md), for AWS only.

| | Before | After |
|---|---|---|
| Regions of EventBridge and MSK | The SDK was asked for `eventbridge` and `msk`, which it does not know. Both services stopped before the first request, in every scan | The SDK is asked for `events` and `kafka` |
| Report | Both services are "failed" (`ServiceFetchFailed`), and their rules give no result | Buses with their rules and targets, and clusters with their policies, are there and are checked |
| Access refused | Not reached | A gap that names the operation and the Region |

**Why it was not noticed:** the tests of both services gave them a Region and did not ask for the list of Regions. It was found by the synthetic reports of ticket 42.

**Threat.** An event bus or a cluster whose policy lets in other accounts, or everyone, was not found. The report never said that it was secure.

## Permissions

None that is new in the [documented policy](../../../docs/aws-policy/): `events:ListEventBuses`, `events:ListRules`, `events:ListTargetsByRule`, `kafka:ListClustersV2` and `kafka:GetClusterPolicy` were in it. But no scan used them before. A role with an own, smaller policy
gets gaps for them.

## Tests

`tests/test_aws_service_names.py`: the SDK has Regions for the name that each collector asks for, so a new service with a wrong name fails; both services are read in a scan from end to end; a refused list is a gap.

## Limits

Synthetic accounts only. No AWS account was asked.

## Rollback

Revert the commit. Both services are "failed" again.
