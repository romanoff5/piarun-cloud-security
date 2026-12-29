# Joining the AWS services: what is left to write

Requirement for [ticket 30](../pci-01r/issues/30-aws-preprocessing.md), written on 2026-12-29. Its author has read the inherited file; whoever writes the code has not.
The [conditions for every ticket](../pci-01r/spec.md#conditions-for-every-ticket) hold, and the rules of the [requirement of the base](base-requirement.md) and of the [network services](network-requirement.md#for-all-services) for style, messages, gaps and limits.

**Closed, with their Git history:** everything in `ScoutSuite/` except `ScoutSuite/bridge/`, the same files of upstream, and `.claude/`, which can hold older copies. Searches leave these folders out. No `git blame`, no `git log -p`, no tool in `tools/` whose name begins with `pci_inherited` or `pci_provenance`.

After collection, AWS services are plain dictionaries: `services['ec2']['regions'][REGION]['vpcs'][VPC]['instances'][ID]`. Keys are text, also numbers. Steps write into them; nothing is copied unless this page says so. A service that the scan did not select is `{}`.

**Tests:** `tests/contract/test_aws_steps_network.py`, `test_aws_steps_groups.py`, `test_aws_steps_identities.py`, `test_aws_steps_surface.py`, with the inventories in `tests/contract/joined_services.py`. All passed with the inherited code. They go through the program, so they pass when the bridge uses the steps.
Where this page describes something that looks wrong, it is so today. **Keep it.** Those places are marked *(open question)*; one short comment in the code may say so. They are decisions of the owner.

## Place

Everything is new in `piarun/providers/aws/steps/`. "There" are files with own code of the owner: use them and leave them.

| File | There | Missing |
|---|---|---|
| `instance_inventory.py` | `inventory_status(ec2, regions_limited)`, `add_instances(role, instances_of_profiles)`, `add_inventory_status(roles, status)`, `add_to_subnets(regions_of_vpc, instances)` | – |
| `classic_tls.py` | `describe_tls_policies(region)` | – |
| `correlations.py` | The steps of the owner's correlations, functions with one `ScanData` | – |
| `__init__.py` | Empty | – |
| `scan_data.py` | – | `ScanData` |
| `step.py` | – | `Step`, `run_steps` |
| `order.py` | – | `STEPS`, `join_services(data)` |
| Topics below, one or more files each; names are yours | – | The steps |

- **`ScanData`**, a dataclass: `services` (`{service: data}`), `selected` (names of the services of this scan), `account_id`, `regions_limited=None`, `network_names=None` (a `CidrNames` of `resources/ec2/cidr_names.py`, or `None` if the user gave no file); and three results that start empty:
  `group_places` and `subnet_places`, `{ID: {'region': …, 'vpc_id': …}}`, and `surfaces`.
- **`Step`**, a frozen dataclass: `name` (short, lower case, with hyphens; it will be part of a gap), `needs` (services that must be selected, a tuple), `run` (a function with the `ScanData`).
- **`run_steps(data, steps)`** runs, in this order, the steps whose `needs` are all in `data.selected`. An error of a step leaves the function for now: the scan ends as today. [A second version](#second-version) changes this.
- **`join_services(data)`** runs `STEPS`. The bridge `ScoutSuite/bridge/aws_steps.py`, which is there, calls it and takes the three results over into the report.

## Failures

- **"Failure"** below means: a message with `report_failure` of `piarun.providers.aws` (what could not be joined, with type and text of the error), and the step goes on with the next one of what the text names. The message becomes a gap of the scan. Without a failure there is no message.
- An error that this page does not call a failure leaves the step. **"Necessary"** means: read so that it raises if it is missing.
- **Missing names on the way** to the resources of a step (a Region without `vpcs`, a VPC without `network_acls`) are no failure: there is nothing. A Region, VPC or resource that is `None` is a failure and costs only itself. This holds for the steps marked *walk*; for the others the way is necessary.
  An empty Region or VPC on the way: either is fine.

## Order

The order matters: the lists of users grow in it, and later steps read what earlier ones wrote.

| No. | Needs | What |
|---:|---|---|
| 1 | – | Places of subnets, from `vpc` |
| 2 | `ec2` | Places of security groups |
| 3 | `ec2` | Names of groups in grants |
| 4 | `ec2` | Zones and Regions with instances |
| 5 | `ec2` | Last snapshot of a volume |
| 6 | `ec2`, `iam` | Instances of roles |
| 7 | `ec2`, `vpc` | Instances of VPCs, then of subnets |
| 8 | `ec2`, `codebuild` | Build projects that use a group |
| 9 | `awslambda`, `iam` | Functions of roles |
| 10 | `elbv2`, `ec2` | Groups of load balancers |
| 11 | see the file | The first part of `correlations.py`: `BEFORE_BUCKETS` |
| 12 | `s3`, `iam` | Who may use a bucket |
| 13 | see the file | `AFTER_BUCKETS` of `correlations.py` |
| 14 | `elb` | TLS policies of Classic Load Balancers |
| 15 | `emr`, `ec2`, `vpc` | VPC of EMR clusters |
| 16 | `ec2` | Names of networks, only if `network_names` is there |
| 17 | see the file | `RECONCILIATIONS` of `correlations.py` |
| 18 | – | Old surfaces are removed |
| 19 | `ec2` | Users of security groups |
| 20 | `cloudformation` | Roles of stacks |
| 21 | `vpc` | Network ACLs; flow logs; peering connections |
| 22 | – | Attack surfaces of `ec2`, `elb`, `elbv2`, `elasticache`, `rds`, `redshift`, each only if selected |
| 23 | – | Surfaces of groups of services |

The three lists of `correlations.py` hold `Step`s already. `Step` is imported there from `step.py`.

## Topics

**1, 2. Places** *(walk)*. For every subnet and every security group: its Region and VPC. If an ID appears twice, the first one stays.

**3. Names in grants** *(walk)*. A rule is at `security_groups.ID.rules.{ingress,egress}.protocols.PROTOCOL.ports.PORT`; its `security_groups` is a list of grants, or missing. Each grant with the necessary `GroupId`:

| Grant | `GroupName` |
|---|---|
| To the group that has the rule | Its `name` |
| Otherwise, if `UserId` is the account | The `name` of the group in the VPC `VpcId`, or in the VPC of the rule if the field is missing, in the same Region. `None` if the group is unknown |
| Otherwise, if `PeeringStatus` is there | Not set |
| Otherwise | Not set, and a warning in the log, which is no failure |

A failure costs the other grants of the same port.

**4. Zones.** `ec2.number_of_regions_with_instances`: how many Regions have an `instances_count` above 0. In each Region `instances_availability_zones`: how many different `availability_zone` its instances have; a missing one counts as one value.

**5. Snapshots.** Every volume of a Region gets `LastSnapshotDate`: the latest `start_time`, compared as text, of the snapshots of this Region with its ID as `volume_id` and the `state` `completed`; `None` without one.

**6. Instances of roles.** For each instance with a truthy `IamInstanceProfile` that has a truthy `Id`: `{profile ID: [instance IDs]}`, in the order of Regions, VPCs and instances. A VPC without `instances` has none; the field `IamInstanceProfile` is necessary. Then `add_instances` for every role, and `add_inventory_status` with `inventory_status`.

**7. Instances of networks.** Every instance of a Region and VPC whose `instances_count` are above 0, once: if an ID appears twice, the last Region and VPC count, at the place of the first in the order. In the service `vpc` its Region and VPC are necessary; the VPC gets the ID in the list `instances`, once. The list is not made for a VPC without instances. Then `add_to_subnets` with the `regions` of `vpc` and
the instances as dictionaries with `id`, `region`, `vpc`, `SubnetId`.

**8. Build projects.** For every project (`regions.REGION.build_projects`) that has both `vpc` and `security_groups`: each of these groups in EC2, same Region and this VPC, gets in `used_by.resource_type.codebuild_project` the entry `{'id': arn, 'name': name}`. `used_by.resource_type` is without the name of the service, unlike in step 19. The first failure ends the whole step.

**9. Functions of roles.** Every function gets `region`. Every role gets `awslambdas_count`, and if there are functions whose `role_arn` is its `arn`, `awslambdas`: `{name of the function: function}`. Two functions with the same name in two Regions are one entry, the last one *(open question)*.

**10. Groups of load balancers** (`regions.REGION.vpcs.VPC.lbs.ID.security_groups`, a list). An entry whose `GroupId` is a group of EC2 in the same Region and VPC is replaced by **the same object** that EC2 has, not a copy, and this gets `GroupId`. Region and VPC are necessary in EC2.
Then the entry gets `valid_inbound_rules` from its `ingress` rules and `valid_outbound_rules` from `egress`: whether the port is one of the keys of the `listeners` of the load balancer, or is `N/A`. The last port of all protocols decides *(open question)*; without a port there is no field. An entry that EC2 does not know has no rules.

**12. Buckets.** `services.iam.permissions` is a tree: `Action`, action, kind (`users`, `groups`, `roles`), `Allow` or `Deny`, identity, `Resource`, resource, source (`inline_policies`, `policies`), policy: `{'condition': …}`. Only `Action`, `Allow` and `Resource` count here. Actions: `*` and those that begin with `s3:`, without `s3:ListAllMyBuckets`.
Resources: `*` and those that begin with `arn:aws:s3:`. The bucket is the text before the first `/` and after the last `:` in it. `*` means every bucket; otherwise it is the ID of a bucket, not its name, so a bucket that is named is not found *(open question)*. An unknown bucket is no failure.
Each such bucket gets under the kind `{identity: {source: {policy: {'condition': …}}}}`, all sources and policies together; for the same policy the last condition stays, in the order of the tree. `KIND_count` is the number of identities under the kind.

**14. TLS policies** *(walk)*: `describe_tls_policies(region)` for every Region. A failure costs the Regions after it too.

**15. VPC of EMR clusters.** All clusters of a Region are in the entry `EMR-UNKNOWN-VPC` of its `vpcs`, a dictionary with `clusters`. For each, in their order, look at `Ec2InstanceAttributes`:

- `EmrManagedMasterSecurityGroup` is the group of the cluster if the field is there. Otherwise `RequestedEc2SubnetIds` are its subnets if the field is there. With neither: a warning in the log, and the cluster stays.
- **What a cluster does not say is taken from the clusters before it in the same Region** *(open question, X-59)*: group, subnets and the VPC that was found are remembered from one cluster to the next.
- The VPC is that of the group in `group_places`; if the group is not there, that of the last of the subnets that is in `subnet_places`. With neither: a warning in the log, and the cluster stays.
- With a VPC, the cluster moves to `vpcs[VPC]['clusters'][ID]`, the same object.
- If two or more of the subnets are known, the cluster is shown in the VPC, but nothing more is taken out of `EMR-UNKNOWN-VPC` in this Region, and that is a failure *(open question)*: clusters that were taken out before stay out, this one is taken out too, those after it are in both places.
- `EMR-UNKNOWN-VPC` goes away if no cluster is left in it, also if there was none.
- A Region without `EMR-UNKNOWN-VPC` stays as it is. `clusters` is necessary; a failure costs the Region.

**16. Names of networks** *(walk)*: `network_names.add_to(port)` for every port of every rule, in both directions. A failure costs the other ports of the same protocol.

**18, 22, 23. Attack surface.** `services.SERVICE.external_attack_surface` is `{address: {'protocols': {PROTOCOL: {'ports': {PORT: {'cidrs': [networks]}}}}}}`.

- 18 removes it from the selected ones of `ec2`, `elb`, `elbv2`, `rds`, `redshift`. That of `elasticache` stays, and grows if a saved report is joined again *(open question)*.
- **"Shown with the groups"**: the address is there, also without ports. If `ec2` is selected, the `ingress` rules of each group in EC2, same Region and VPC, are added in the order of the groups. Only ports with `cidrs` count, and their networks are appended to those that are there.
  - Without listeners: every port, under its own text.
  - With listeners: for a port text of two numbers, `FROM-TO`, each listener with FROM < listener < TO, under the text of the listener. The ends do not count, FROM or TO of 0 never matches, and **a rule for one port or for `ALL` never matches** *(open question)*. Other texts match nothing.
  - An unknown group is a failure that ends the groups of this address. What was added stays.
- **`ec2`** *(walk)*: interfaces at `instances.ID.network_interfaces.ID`. For each entry of its list `PrivateIpAddresses`, so nothing without one, and twice with two *(open question)*: the `PublicIp` of a truthy `Association` of the interface, then each `Ipv6Address` in `Ipv6Addresses`, shown with the groups `Groups[].GroupId`, without listeners.
  The address also gets `InstanceName`, the `name` of the instance, and `PublicDnsName` if the `Association` has one. The field `external_attack_surface` is there as soon as there was one such entry. A failure costs only this entry.
- **`elb`** (`elbs`) and **`elbv2`** (`lbs`) *(walk)*, for each load balancer. A failure costs only this one. `DNSName` is necessary and is the address; with it the field `external_attack_surface` is there.
  - A balancer of the `Type` `gateway` without `DNSName` or without `Scheme` is skipped, without a failure.
  - `elbv2` of the `Type` `network` (`Type` is necessary in `elbv2`): for each listener, `{'CIDR': '0.0.0.0/0'}` at its `Protocol` and its port, also if the balancer is internal *(open question)*.
  - `elbv2` with the `Scheme` `internet-facing`: a new address, shown with the groups `security_groups[].GroupId` and the keys of `listeners`.
  - `elb` with this `Scheme`: `{'CIDR': '0.0.0.0/0'}` at `TCP` and the key of each listener. `TCP` is there also without a listener.
  - `Scheme` is necessary for all but `network`. Another one shows nothing.
- **`rds`** (`instances`), **`redshift`** and **`elasticache`** (`clusters`) *(walk)*: the field `external_attack_surface` is there as soon as there is a resource. A failure costs only this one.
  - `rds` and `redshift` with a truthy `PubliclyAccessible`: `Address` of `Endpoint`, shown with the groups `VpcSecurityGroups[].VpcSecurityGroupId` and one listener, the `Port` of `Endpoint`. All necessary.
  - Otherwise, if `ConfigurationEndpoint` is there: its `Address` without `.cfg`, with the groups `SecurityGroups[].SecurityGroupId`, which may be missing, and its `Port`.
- **23**: `data.surfaces` is always `{'compute': {'summaries': {'external_attack_surface': …}}, 'database': …}`: the addresses of `ec2`, `elb`, `elbv2`, and of `rds`, `redshift`. For the same address the last one stays. `elasticache` is not in it *(open question)*.

**19. Users of security groups** *(walk)*. A group in EC2 gets `used_by.SERVICE.resource_type.KIND.STATE`, a list of `{'id': …, 'name': …}`; the ID is the key of the resource. Services in this order, each only if it is selected; places are `regions.REGION.vpcs.VPC.KIND.ID`:

| Service | Kind | State | Groups |
|---|---|---|---|
| `emr` | `clusters` | `Status.State` | `Ec2InstanceAttributes.EmrManagedMasterSecurityGroup`, then `EmrManagedSlaveSecurityGroup`: one ID each, so a cluster can be there twice |
| `ec2` | `network_interfaces` | – | `Groups[].GroupId` |
| `elb` | `elbs` | `Scheme` | `security_groups[].GroupId` |
| `elbv2` | `lbs` | `State.Code` | `security_groups[].GroupId` |
| `elasticache` | `clusters` | `CacheClusterStatus` | `SecurityGroups[].SecurityGroupId` |
| `rds` | `instances` | `DBInstanceStatus` | `VpcSecurityGroups[].VpcSecurityGroupId` |
| `redshift` | `clusters` | `ClusterStatus` | `VpcSecurityGroups[].VpcSecurityGroupId` |

- In a state `.` becomes `_`. Without a kind of state, and if the state is empty or `None`, the list is directly under the kind. If the kind already has the other form, that is a failure.
- The state is necessary, also for a resource without groups. If the field with the groups is missing, the resource uses none, without a failure. A single value in place of a list is one group.
- The group is that of the same Region and VPC. An unknown group is a failure that ends the groups of this resource; those before it stay. The only exception: in `elb`, an unknown group of the VPC `ec2_classic` (a constant of `piarun.providers.aws`) is no failure.
- For `emr`, a failure with the first field does not cost the second one.

**20. Roles of stacks** *(walk)* (`regions.REGION.stacks`). `RoleARN` leaves the stack, and `iam_role` is `{'name': …, 'id': …}` of the role in IAM with this `arn`; both `None` if there is none, also if IAM was not selected. If the roles cannot be read, `iam_role` is `None`, and that is a failure.

**21. Network ACLs** *(walk)* (`vpcs.VPC.network_acls`), two parts for each ACL; a failure in one does not cost the other:

- Each subnet in `Associations[].SubnetId`, in the same VPC, gets `network_acl`: the ID of the ACL. An unknown subnet is a failure that ends the list.
- For `ingress` and `egress`: `allow_all_ingress_traffic` is the key of the first rule, in numeric order, that lets everything in: `RuleAction` `allow`, `CidrBlock` `0.0.0.0/0`, `port_range` `1-65535`, `protocol` `ALL`; otherwise the number 0. A `deny` before it ends the search *(open question, X-07)*.
  Then `use_default_ingress_rules`: whether there are exactly two rules and the number of this rule is 100. The same with `egress`.

**21. Flow logs** *(walk)* (`regions.REGION.flow_logs`), by the necessary `resource_id`. Lists are `flow_logs`, and each ID is in them once. A failure costs only this log.

- `vpc-…`: the VPC in the same Region and every one of its `subnets`, which are necessary. An unknown VPC was deleted: a debug message in the log, no failure.
- `subnet-…`: the subnet at its place in `subnet_places`. An unknown one is a failure *(open question)*.
- Anything else: a warning in the log, no failure.

**21. Peering connections** *(walk)* (`regions.REGION.peering_connections`). A failure costs only this one, and it has no `peer_info` then.

- Our side is `AccepterVpcInfo` if its `OwnerId` is the account, otherwise `RequesterVpcInfo`. Its `VpcId` is our VPC, in the Region of the connection. If this Region does not have the VPC, the Region is the `Region` of `AccepterVpcInfo`, whichever side is ours.
- If the report has this Region, the VPC is necessary there and gets the ID of the connection in the list `peering_connections`, once.
- `peer_info` is a deep copy of the other side without `PeeringOptions`, with `name`: its `OwnerId`.

## Not to write

Metadata names three more relations that never have data, so nothing is lost: groups of Lambda functions and of EFS file systems, and the delivery role of a flow log. They are an open question too.

## Second version

The acceptance of the ticket, a missing input is a gap and does not stop the scan, comes in a commit of its own after the first version was compared. Until then an error ends the scan with exit code 105, as today.

## Done when

- The four test files pass, and the comparison with today's program finds no difference. The author of this page runs it and names differences by input and output.
- `flake8`, `tools/architecture_ratchet.py` and `tools/pci_boundaries.py` have no problems.
