# 87 — D-24: split address ranges that are the whole internet

Status: done
Phase: PCI-02A. Size: S. Blocked by: -.
Approval: the owner, 2026-12-25 (E-31).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Ranges that together are every IPv4 or IPv6 address, such as `0.0.0.0/1` and `128.0.0.0/1`, count as the whole internet.

## Scope

- One function for all, `ScoutSuite/core/address_ranges.py`, taken from the CIS rules, which were right.
- `ec2-public-instance-https-open-to-world`, `elbv2-internet-facing-alb-without-waf`, `elbv2-waf-backend-public-bypass-candidate` (warning) and `ec2-security-group-all-egress-to-world` (review).
- Also `eks-public-api-unrestricted` (warning), which had the same defect and was not named in X-21.
- Rules of several security groups of one interface or load balancer add up. Ports do not. The evidence names each range that is needed.
- Not in scope: X-23, the inherited rules that compare one range at a time.

## Tests

- `tests/test_pci02a_split_ranges.py`: 25 of 54 tests failed with the former code.

## Acceptance

- X-21 is marked as repaired.
- Afterwards, on the owner's request: the rationale texts of four rules (direct HTTPS, unlimited egress, load balancers without a WAF, public EKS API) name split ranges too.
- Limit: ranges that leave out a part, for example all public addresses without the private ones, or `2000::/3`, are not the whole internet, as in the CIS rules.

## Rollback

Revert the commit.
