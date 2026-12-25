# P6-E: evidence for more CIS 7.1.0 controls

Ten controls that were unmapped now have candidate rules in `cis-foundations-7.1.0-partial.json` (44 rules, 40 of 94 controls).
A candidate rule is evidence, not proof of compliance. The control numbers follow the order of the already mapped controls and
of earlier public benchmark versions. **They were not checked against the licensed 7.1.0 text.**

No new AWS call or permission is needed. `resources/cis_evidence.py` derives every status from stored data, so it also works
when a saved report is evaluated again.

| Control | Rule | Flagged when | Unknown when | Default ruleset |
|---|---|---|---|---|
| 2.13 | `iam-user-with-policies` | A user has inline or attached policies | The policy list or the user's inline policies could not be read | Inline only, as before |
| 2.15 | `iam-no-support-role` | `AWSSupportAccess` is attached to nobody | The policy list is incomplete | On, warning |
| 2.18 | `accessanalyzer-not-configured`, `accessanalyzer-no-external-access-analyzer` | A Region has no analyzer, or none that is active and reports external access | The analyzer list is incomplete | On |
| 4.7 | `vpc-without-active-flow-log` | No working flow log records rejected traffic for the VPC or for each of its subnets | The flow log list failed, or the VPC is shared by another account | Off |
| 4.8, 4.9 | `s3-bucket-object-write-logging-disabled`, `...-read-...` | No running trail records every write or read event of the bucket | CloudTrail was not scanned in the bucket's Region, or a trail's selectors could not be read | Off |
| 6.1.2 | `ec2-security-group-opens-cifs-to-all` | TCP 445 is open to every IPv4 or IPv6 address | The port is open to a managed prefix list | On, danger |
| 6.2 | `vpc-network-acl-opens-remote-admin-ports` | The ACL accepts SSH or RDP from any address, in rule order | An entry could not be parsed | Off |
| 6.3, 6.4 | `ec2-security-group-opens-remote-admin-ipv4`, `...-ipv6` | SSH or RDP is open to every IPv4 or IPv6 address | The port is open to a managed prefix list | Off |

The rules marked "Off" overlap with rules that the default ruleset already runs. They are on in `detailed` and in the CIS
profile.

## Behaviour changes

- `iam-no-support-role` could never report anything: the collector lists attached policies only, so an unattached
  `AWSSupportAccess` was never seen and the CIS 1.2.0 and detailed rulesets silently passed it. The rule ID is unchanged; its
  item is now `iam.support_access.support`, and it is a warning in `default` and `detailed`. This closes quality-gate gap A-39.
- `iam-user-with-policies` for attached policies is now unknown, not clean, if the policy list was denied.

- `vpc-routing-tables-with-peering` could never report anything, because route tables were not collected. They are now read
  (`ec2:DescribeRouteTables`, already in the policy) in Regions that have a peering connection. The rule reports a connection
  if a route covers a complete CIDR block of the peer VPC. It is unknown if the route tables could not be read, the route
  uses a prefix list, or the peer reports no CIDR block. Routes on the peer's side in another account are not visible.
  Control 6.6 stays a manual review.
- A failed list of peering connections or route tables is now recorded as a collection gap of the VPC service.

## Limits

- Remote administration means TCP 22, TCP 3389 and UDP 3389. Port ranges, all-protocol rules and address blocks that add up to
  the whole internet count. A large block that is not the whole internet does not.
- CloudTrail Lake event data stores are not collected, so logging that exists only there is reported as missing.
- An organization's Access Analyzer in another account is not visible from this account.
- Older saved reports lack `flow_logs_inventory_status` on the VPC and `owner_id`; the flow log rule is unknown for them.

Tests: `tests/test_p6e_cis_evidence.py`, on resources built by the real collectors, and `tools/verify_report_e2e.py`.
Rollback: revert the commit. Reports made with this version stay readable by the previous one.
