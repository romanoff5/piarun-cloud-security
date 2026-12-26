# Network services: what is left to write

Requirement for [ticket 26](../pci-01r/issues/26-aws-collectors-network.md), written on 2026-12-26. Its author has read the inherited files; whoever writes the code has not.
The [requirement of the base](base-requirement.md) names files that stay closed, and its rules hold here too. The [conditions for every ticket](../pci-01r/spec.md#conditions-for-every-ticket) hold as well.

**Closed, with their Git history:** everything in `ScoutSuite/providers` and `ScoutSuite/data`, the same files of upstream, and `ScoutSuite/core/fs.py`. Searches leave these folders out.

Own code of the owner is already in the files named here and is **not written again**: use it and leave it. Only the parts called "missing" are missing.

## For all services

- Use the names of `piarun.providers.aws`: `AWSFacadeUtils`, `AWSBaseFacade`, `IncompleteList`, `RegionResources`, `AWSResources`, `AWSCompositeResources`, `Regions`, `format_arn`, `get_name`, `get_keys`, `get_non_provider_id`,
  `run_concurrently`, `get_and_set_concurrently`, `map_concurrently`, `ec2_classic`, `report_failure`; and `every_page` of `facade/listings.py`. Look at `facade/kms.py` and `resources/kms/` for the style.
- **Lists** come from `AWSFacadeUtils.get_all_pages` unless this page says `every_page`. If a list raises: the gap `record_listing_failure(service, error, operation, region=region)`, a message with `report_failure`, and an empty `IncompleteList`,
  unless this page says otherwise. `get_all_pages` leaves gap and message for a refusal itself and returns the pages before it. Pages before another failure, such as throttling, are lost today; that is an open question for the owner, so keep it.
- `AWSFacadeUtils.get_client` can return `None`; it has recorded that itself.
- **A warning** goes to `logging.getLogger('scout').warning` and is no message of the report.
- Call the facades of other services and the methods named in quotation marks by these names: tests use them.
- A class of resources reads its list from the facade and keeps each entry under its ID, in the order of AWS. If an entry cannot be read, the error leaves `fetch_all`; the entries before it stay. The base makes the gap.
- "All fields" means: everything that AWS and the facade put into the entry, under the same names.
- `arn` is made with `format_arn(facade.partition, service, region, account, 'TYPE/ID')`. The tables name service, account and type. Accounts are fields of the entry or `facade.owner_id`; a field that is missing gives `None` in the text.
- Many classes here differ only in a few names. Avoid duplication with a small common part if that makes it shorter and clearer.
- Limits: files 200 lines, functions 50, classes 150, five parameters, cognitive complexity 15, lines 127 characters. `python -B tools/architecture_ratchet.py` and `python -m flake8 PATH` check it.

`tests/contract/network_collection.py` collects one service for the tests. Every test named here passed with the inherited collector.

## 1. Direct Connect, Route 53, CloudFront

`tests/contract/test_aws_direct_connect.py`, `test_aws_route53.py` and `test_aws_cloudfront.py` say what they do.

| File in `piarun/providers/aws/` | There | Missing |
|---|---|---|
| `facade/cloudfront.py`, `resources/cloudfront/origins.py` | Everything | Nothing |
| `facade/directconnect.py` | – | `DirectConnectFacade` |
| `facade/route53.py` | – | `Route53Facade` |
| `resources/directconnect/base.py`, `connections.py` | – | `DirectConnect`, a `Regions` for `directconnect` with the child `(Connections, 'connections')`; `Connections` |
| `resources/route53/base.py`, `domains.py`, `hosted_zones.py` | – | `Route53`, a `Regions` for `route53domains` with the children `domains` (`Domains`) and `hosted_zones` (`HostedZones`); these two |
| `resources/cloudfront/base.py`, `distributions.py` | – | `CloudFront`, an `AWSCompositeResources` with the attribute `service = 'cloudfront'` and the child `(Distributions, 'distributions')`; `Distributions` |

- `get_connections(region)`: `connections` of `DescribeConnections`, one request without pages. Without a client `[]`. After a failure the gap of `DescribeConnections` **without** Region, a message and `[]`.
- `get_domains(region)`: `ListDomains` of `route53domains`, key `Domains`. The gap of a raised error has the service `route53`.
- `get_hosted_zones()`: `ListHostedZones` of `route53`, key `HostedZones`, without a Region. `get_resource_records(hosted_zone_id)`: `ListResourceRecordSets`, key `ResourceRecordSets`, for one zone.
  After a raised error both leave gap and message (without Region) and return `None`. The class `HostedZones` then fails on the missing list, which leaves a second gap. Keep both for now; it belongs to the open question above.
- **Connection**, "_parse_connection(raw)", ID `connectionId`: all fields, with `id` and `name` in place of `connectionId` and `connectionName`. ARN: `directconnect`, `ownerAccount`, `connection`.
- **Domain**, "_parse_domain(raw)", ID `get_non_provider_id(DomainName)`: `id`, `name` (`DomainName`), `auto_renew`, `transfer_lock`, `expiry` from the AWS fields of these names, `None` if missing. ARN: `route53`, the owner of the facade, `domain`, with the ID.
- **Hosted zone**, "_parse_hosted_zone(raw)", async, ID `Id`: `id`, `name`, `caller_reference`, `config`, `resource_record_set_count` from the AWS fields of these names, `None` if missing; `resource_record_sets` from the facade. ARN: `route53`,
  the Region of the class, an empty account, `hosted-zone`, with `Id` as it is, although that begins with `/hostedzone/`.
- **Distribution**, "_parse_distributions(raw)", ID `Id`. No Region. Only these fields, `None` if missing: `id` and `name` (both `Id`), `arn` (`ARN`), `aliases`, `status`, `cache_behaviors`, `restrictions`, `origins`, `domain_name`, `web_acl_id`
  (`WebACLId`), `price_class`, `enabled`, `default_cache_behavior`, `is_ipv6_enabled` (`IsIPV6Enabled`), `comment`, `http_version`, `viewer_certificate`, `custom_error_responses`, `last_modified_time`, `origin_groups`, and
  `origin_protocol_policies(origins)` of `origins.py` under this name. The others come from the AWS fields of the same names in capitals.
- `CloudFront.fetch_all(partition_name='aws', **kwargs)` reads the child.

## 2. VPCs and Classic Load Balancers

`tests/contract/test_aws_elb.py` says what they do.

| File in `piarun/providers/aws/` | There | Missing |
|---|---|---|
| `resources/elb/tls_policies.py` | Everything: `policy_verdict`, `distinct` | Nothing |
| `resources/vpcs.py` | – | `Vpcs`, the common base of every service whose resources are listed by VPC |
| `facade/elb.py` | – | `ELBFacade` |
| `resources/elb/base.py` | – | `ELB`, a `Regions` for `elb` with the children `vpcs` (`ELBVpcs`) and `elb_policies` (`Policies`) |
| `resources/elb/vpcs.py`, `load_balancers.py`, `policies.py` | – | `ELBVpcs`, a `Vpcs` with the child `(LoadBalancers, 'elbs')`; `LoadBalancers`; `Policies` |

**`Vpcs(facade, region)`** is an `AWSCompositeResources` with the attribute `region`. Subclasses in many modules, also outside of `piarun`, only set `_children`; a child class gets `region` and `vpc` (the VPC ID) as named arguments. Subclasses may call `super().fetch_all()` and go on.

- `fetch_all()`: `facade.ec2.get_vpcs(region)`, then `AWSFacadeUtils.record_incomplete(scope, vpcs, 'DescribeVpcs', region)`. The scope is the name of the folder of the module of the subclass, such as `elb` for `….resources.elb.vpcs`, because every service that
  walks through VPCs is blind without this list. Then every VPC under its ID, then the children of all VPCs.
- **VPC**, "_parse_vpc(raw)": `id`, `cidr_block`, `default` (`IsDefault`), `state`, all necessary, so a missing one is an error; `owner_id` (`OwnerId`, or `None`); ARN: `vpc`, `OwnerId`, `virtual-private-cloud`. `name` is the value of the **first** tag
  `Name`, even if it is empty, otherwise the ID. So `get_name` does not fit here.

**`ELBFacade(session)`**

- `get_load_balancers(region, vpc)`: those of `DescribeLoadBalancers`, key `LoadBalancerDescriptions`, that are in this VPC. The list is read once for a Region, although several VPCs and the policies ask at the same time: one lock and one entry for each Region, in
  dictionaries that belong to the instance and have `cache` in their names (a test looks for that). A failed reading is not kept; the next one who asks tries again.
- Before the list is kept, each load balancer gets `VpcId`: its `VPCId`, or `ec2_classic` if that is missing or empty; and two details, read side by side for all of them: `attributes` (`LoadBalancerAttributes` of `DescribeLoadBalancerAttributes`)
  and `Tags` (those of the one entry in `TagDescriptions` of `DescribeTags`). A detail that fails leaves only a message.
- `get_policies(region)`: for every load balancer in the list the policies that its listeners name: `DescribeLoadBalancerPolicies` with the load balancer and the sorted names without duplicates, no request without a name. Each policy gets `load_balancers`, a list with this
  one name. A failure for one load balancer leaves gap and message and keeps the policies of the others.
- If the list of load balancers raises: the usual gap (`elb`, `DescribeLoadBalancers`, Region), message and empty `IncompleteList`, for each of the two methods.

**Resources**

- **`LoadBalancers(facade, region, vpc)`**, "_parse_load_balancer(raw)", ID `get_non_provider_id(name)`: only `name` (`LoadBalancerName`); `DNSName`, `CreatedTime`, `AvailabilityZones`, `Subnets`, `Scheme`, `attributes` under these names (`get_keys`); `security_groups` as `[{'GroupId': …}]`;
  `listeners`: the `Listener` of every description under its `LoadBalancerPort`; `instances`: their IDs; `tags` as `{key: value}`, only if there are any; ARN: `elb`, the owner of the facade, `load-balancer`, with the name. `SecurityGroups`, `ListenerDescriptions` and `Instances` are necessary.
- **`Policies(facade, region)`**: `distinct(policies of the facade)` returns `{(name, content): raw policy}`, one entry for policies that are equal. The ID is `get_non_provider_id(name)`, but `get_non_provider_id(name + content)` if several entries have this name.
  "_parse_policy(raw)" returns `(get_non_provider_id(name), policy)`: all fields, with `name` in place of `PolicyName`, `reference_security_policy` from `policy_verdict(raw)`, and ARN: `elb`, an empty account, `policy`, with the name.

## 3. Application, network and gateway load balancers

`tests/contract/test_aws_elbv2.py` says what they do.

| File in `piarun/providers/aws/` | There | Missing |
|---|---|---|
| `facade/elbv2_details.py`, `resources/elbv2/details.py` | Everything | Nothing |
| `facade/elbv2.py` | – | `ELBv2Facade(ELBv2DetailsFacade)` |
| `resources/elbv2/base.py`, `vpcs.py` | – | `ELBv2`, a `Regions` for `elbv2` with the child `(ELBv2Vpcs, 'vpcs')`; `ELBv2Vpcs`, a `Vpcs` with the child `(LoadBalancers, 'lbs')` |
| `resources/elbv2/load_balancers.py`, `listeners.py` | – | `LoadBalancers`, `Listeners` |

The other files in `resources/elbv2/` are own code: leave them.

- **`ELBv2Facade`** reads load balancers as `ELBFacade` does: the same list for each Region, `VpcId`, `attributes` and `Tags`, the same failures. The two services differ in names only, so share that code. `DescribeLoadBalancers` has the key `LoadBalancers`, and the VPC is already
  in `VpcId` (`ec2_classic` if missing or empty); `attributes` is `Attributes` of `DescribeLoadBalancerAttributes`; both details take the ARN (`LoadBalancerArn`, `ResourceArns`).
  If `DescribeTags` answers with an error that has `LoadBalancerNotFound` in its text, the load balancer was deleted meanwhile: a warning, no message. (Classic Load Balancers have no such case.)
- The tool that finds the necessary permissions reads the source: each file that asks a service names it as text in `get_client('elbv2', …)` or `get_all_pages('elbv2', …)`, and each operation as an attribute of `client` or as text.
- `get_listeners(region, load_balancer_arn)`: every page of `DescribeListeners`, key `Listeners`. An error leaves the method; the base makes the gap.
- **`LoadBalancers(facade, region, vpc)`** is an `AWSCompositeResources` with the child `(Listeners, 'listeners')`. "_parse_load_balancer(raw)", ID `get_non_provider_id(name)`: all fields, with `arn` and `name` in place of `LoadBalancerArn` and `LoadBalancerName`,
  `security_groups` as `[{'GroupId': …}]` in place of `SecurityGroups` (empty if missing), `tags` as `{key: value}` in place of `Tags` (if `Tags` is there but empty, it stays as it is and there is no `tags`), `isNetwork` (whether `Type` is `network`; `Type` is necessary),
  and `listener_protocols`, `[]` at first.
- `fetch_all()`: the load balancers, then their listeners, then `add_targets(facade.elbv2, region, load balancers)`, then `add_web_acls(…)`, then `listener_protocols`: the `Protocol` of every listener, for those that have listeners.
- **`Listeners(facade, region, load_balancer_arn)`**: "_parse_listener(raw)", ID `Port`: all fields without `ListenerArn`, `LoadBalancerArn` and `Port`, which are necessary. Then `certificates_of(facade.elbv2, region, raw)`, which needs the raw entry, is added.

## 4. EC2

`tests/contract/test_aws_ec2_instances.py`, `test_aws_ec2_disks.py` and `test_aws_security_groups.py` say what they do.

| File in `piarun/providers/aws/` | There | Missing |
|---|---|---|
| `facade/ec2_account.py`, `facade/ec2_user_data.py` | Everything; `EC2UserDataFacade` has `_client(region)` | Nothing |
| `facade/user_data_text.py` | – | `text_of(value)` |
| `facade/ec2.py`, `ec2_lists.py`, `ec2_disks.py`, `ec2_network.py` | – | `EC2Facade(session, owner_id)`, on top of `EC2UserDataFacade`; divide the methods as you think best |
| `resources/ec2/metadata_service.py`, `user_data.py`, `vpc_reviews.py` | Everything | Nothing |
| `resources/ec2/snapshots.py`, `security_group_rules.py` | `_is_public`, `_prefix_lists` | The class `Snapshots`; the rules of a group |
| `resources/ec2/base.py`, `vpcs.py`, `images.py`, `instances.py`, `network_interfaces.py`, `regional_settings.py`, `security_groups.py`, `volumes.py` | – | The classes below |

**`text_of(value)`** decodes user data. `value` is Base64; if its padding is missing, it is decoded as if it were there, also with line breaks or other characters that are not Base64 in it, which are skipped. If the bytes begin with the mark of gzip, the text is what the first compressed
stream holds, in UTF-8; bytes after it are ignored, and any error leaves the function. Otherwise the bytes may be Base64 a second time:
they are decoded again only if they are **strictly** Base64, because a tolerant decoder drops characters of plain scripts. The text is UTF-8, or Latin-1 if it is not valid UTF-8.

**`EC2Facade`**

All gaps have the service `ec2` and the Region, except where this page says otherwise. "By VPC" means the filter `vpc-id`, "own" the filter `owner-id` with the owner of the facade.

| Method | Operation, key | Filter | How |
|---|---|---|---|
| `get_instances(region, vpc)` | `DescribeInstances`, `Reservations` | by VPC | `get_all_pages`; a flat list of the `Instances` of all reservations, each with `ReservationId` and `OwnerId` of its reservation |
| `get_security_groups(region, vpc)` | `DescribeSecurityGroups`, `SecurityGroups` | by VPC | `get_all_pages` |
| `get_network_interfaces(region, vpc)` | `DescribeNetworkInterfaces`, `NetworkInterfaces` | by VPC | `get_all_pages` |
| `get_network_acls(region, vpc)` | `DescribeNetworkAcls`, `NetworkAcls` | by VPC | `get_all_pages` |
| `get_vpcs(region)` | `DescribeVpcs`, `Vpcs` | – | `every_page` |
| `get_subnets(region, vpc)` | `DescribeSubnets`, `Subnets` | by VPC | `every_page`, then the flow logs of each |
| `get_images(region)` | `DescribeImages`, `Images` | own | `every_page` |
| `get_volumes(region)` | `DescribeVolumes`, `Volumes` | – | `get_all_pages`, then the key manager of each |
| `get_snapshots(region)` | `DescribeSnapshots`, `Snapshots` | own | `get_all_pages`, then the attribute of each |
| `get_flow_logs(region)` | `DescribeFlowLogs`, `FlowLogs` | – | `get_all_pages`, once for each Region |
| `get_peering_connections(region)` | `DescribeVpcPeeringConnections`, `VpcPeeringConnections` | – | `get_all_pages`; the gap of a raised error has the service `vpc` |
| `get_route_tables(region)` | `DescribeRouteTables`, `RouteTables` | – | the same |

- `failed_vpc_listings`: a set of `(region, vpc, 'instances')` and `(region, vpc, 'network_interfaces')` for the lists that were not read completely, whether the error was raised or `get_all_pages` returned an `IncompleteList`. The set, and everything else that the facade remembers, belongs to the instance;
  dictionaries that remember answers have `cache` in their names.
- Flow logs: one lock for each Region. The result is kept in every case, also the empty `IncompleteList` of a failure, so there is one request, one gap and one message although every subnet asks.
- "_get_and_set_subnet_flow_logs(subnet, region)": `flow_logs`, those whose `ResourceId` is the subnet or its VPC; `flow_logs_inventory_status`, `failed` if the list is an `IncompleteList`, otherwise `complete`.
- The key manager of a volume: `KeyManager`, from `KeyMetadata` of `kms:DescribeKey` for its `KmsKeyId`, one request for each volume; `None` without a key. After a failure `None` and a message, but only a warning if the error has `NotFoundException` in its text.
- "_get_and_set_snapshot_attributes(snapshot, region)": `CreateVolumePermissions` of `DescribeSnapshotAttribute` with the attribute `createVolumePermission`. After a failure the gap of `DescribeSnapshotAttribute` and a message, or a warning if the error has `NotFound` in its text; the field stays missing.
- `get_ebs_encryption(region)`: the whole answer of `GetEbsEncryptionByDefault`. `get_ebs_default_encryption_key(region)`: that of `GetEbsDefaultKmsKeyId`. After a failure a message without a gap, and `None`.

**Resources.** `EC2` is a `Regions` for `ec2` with the children `vpcs` (`Ec2Vpcs`), `images` (`Images`), `snapshots` (`Snapshots`), `volumes` (`Volumes`), `regional_settings` (`RegionalSettings`), in this order.

- `EC2.fetch_all(regions=None, excluded_regions=None, partition_name='aws', **kwargs)`: the children, then `review(vpcs)` for the VPCs of every Region, then `instances_count`, `security_groups_count` and `network_interfaces_count`: for each Region the sum of the counts of its VPCs with the same name, and
  for the service the sum of its Regions.
- `Ec2Vpcs` is a `Vpcs` with the children `instances` (`EC2Instances`), `security_groups` (`SecurityGroups`), `network_interfaces` (`NetworkInterfaces`). After them `add_inventory_status(self, region, facade.ec2.failed_vpc_listings)`.
- **Image**, "_parse_image(raw)": all fields, and `id`, `name` from `ImageId`, `Name`. ARN: `ec2`, `OwnerId`, `amazon-machine-image`.
- **Interface**, "_parse_network_interface(raw)", ID `NetworkInterfaceId`: all fields and `name` (`get_name`). ARN: `ec2`, `OwnerId`, `network-interface`.
- **Volume**, "_parse_volume(raw)": all fields, with `id` in place of `VolumeId`, and `name` (`get_name`). ARN: `ec2`, the owner of the facade, `volume`.
- **Snapshot**, "_parse_snapshot(raw)": only `id`, `name` (`get_name`), `description`, `public` (`_is_public`), `encrypted`, `kms_key_id`, `owner_id`, `progress`, `start_time`, `state`, `volume_id`, `volume_size`, `create_volume_permissions`, `None` if missing. ARN: `ec2`, `OwnerId`, `snapshot`.
- **Regional settings**: one entry with the ID `0` (a number): `ebs_encryption_default` (`EbsEncryptionByDefault`), `ebs_default_encryption_key_id` (`KmsKeyId`), then the entries of `account_imds(facade.ec2, region)`. They are read in this order and put into the entry one by one.
  If one of the first two has no answer, the error of reading it leaves `fetch_all`, with the entry as far as it is. That is an open question for the owner; keep it.
- **Instance**, "_parse_instance(raw)", async, ID `InstanceId`: `id`; `name` (`get_name`); ARN: `ec2`, `OwnerId`, `instance`; `reservation_id`; `availability_zone` of `Placement`, or `None`; `detailed_monitoring_status` from `classify_detailed_monitoring(raw)` of `p4a_monitoring.py`, and `monitoring_enabled`, whether that is `detailed`;
  the entries of `user_data_evidence(status, text, facade.secret_detector)` for the answer of `facade.ec2.get_instance_user_data_evidence(region, id)`; `KeyName`, `LaunchTime`, `InstanceType`, `State`, `IamInstanceProfile`, `SubnetId`, `Tags` under these names (`get_keys`);
  `iam_role`, the last part of the ARN of the profile or `None`, and only with a profile `iam_instance_profile_id` and `iam_instance_profile_arn`; `metadata_options` (`MetadataOptions` or `{}`) and `imds_v2_status` from `imds_v2_status(instance)`;
  `network_interfaces`: for each ID `Association`, `Groups`, `PrivateIpAddresses`, `SubnetId`, `Ipv6Addresses` (`get_keys`). The interfaces, and `Id` and `Arn` of a profile, are necessary.
- **Security group**, "_parse_security_group(raw)": `id`, `name`, `description`, `owner_id` from `GroupId`, `GroupName`, `Description`, `OwnerId`, all necessary; ARN: `ec2`, `OwnerId`, `security-group`; `tags` as `{key: value}` only if `Tags` is there; `rules`: `ingress` and `egress`, each with `protocols` and `count`;
  `is_default_configuration`: a permission for all protocols (`-1`) lets everything out to `0.0.0.0/0`, and another one lets everything in from the group itself.
- **Rules of a group** (`IpPermissions`, `IpPermissionsEgress`): `protocols[protocol]['ports'][port]` is an entry with those of `security_groups`, `cidrs` and `prefix_lists` for which there is something. Permissions with the same protocol and port share one entry.
  The protocol is `IpProtocol` in capitals, or `ALL` for `-1`. The port is `1-65535` unless there are both `FromPort` and `ToPort`; for `ICMP` the name of the type `FromPort` in `ICMP_TYPES`; otherwise one number as text, or `from-to`.
  `security_groups`: the `UserIdGroupPairs` as they are. `cidrs`: `{'CIDR': …}` for every IPv4 range and then every IPv6 range of the permission. `prefix_lists`: from `_prefix_lists`. `count` is the number of pairs and ranges, without prefix lists. A permission that grants nothing still has its port.
  `UserIdGroupPairs`, `IpRanges` and `Ipv6Ranges` are necessary.

## 5. VPC

`tests/contract/test_aws_vpc.py` and `test_aws_network_acls.py` say what they do. VPC is a part of EC2 and has no facade.

| File in `piarun/providers/aws/resources/vpc/` | There | Missing |
|---|---|---|
| `default_vpc_usage.py`, `peering_routes.py`, `p4a_default_vpc.py` | Everything | Nothing |
| `base.py`, `vpcs.py`, `flow_logs.py`, `network_acls.py`, `peering_connections.py`, `subnets.py` | – | The classes below |

- `VPC` is a `Regions` for **`ec2`** with the children `vpcs` (`RegionalVpcs`), `flow_logs` (`FlowLogs`), `peering_connections` (`PeeringConnections`), in this order. `RegionalVpcs` is a `Vpcs` with the children `network_acls` (`NetworkACLs`) and `subnets` (`Subnets`).
  After them `add_usage(facade.ec2, region, its VPCs)`.
- Every list here is also marked for the service: `AWSFacadeUtils.record_incomplete('vpc', list, 'DescribeNetworkAcls', region)`, and so for `DescribeSubnets`, `DescribeFlowLogs`, `DescribeVpcPeeringConnections` and `DescribeRouteTables`.
- **Flow log**, "_parse_log(raw)", ID `FlowLogId`: only `id` and `name` (both the ID), `creation_time`, `deliver_logs_error_message`, `deliver_logs_status`, `flow_log_status`, `resource_id`, `traffic_type`, `log_destination_type`, `log_destination`, `log_format`, `tags`, `max_aggregation_interval`, `None` if missing.
  ARN: `vpc`, an empty account, `flow-log`.
- **Subnet**, "_parse_subnet(raw)": all fields, with `id` and `arn` in place of `SubnetId` and `SubnetArn`; `name` (`get_name`); `CidrBlockv6`: `Ipv6CidrBlock` of the first entry of `Ipv6CidrBlockAssociationSet`, or `None` if that is empty. The set is necessary.
- **Peering connection**, "_parse_peering_connections(raw)": all fields, and `id` and `name`, both `VpcPeeringConnectionId`. ARN: `vpc`, an empty account, `peering-connection`. Then `route_table_inventory_status` (`failed` if the route tables are an `IncompleteList`, otherwise `complete`), and
  `peering_route_status` and `peering_routes` from `peering_routes(connection, route_tables)`. Route tables are read once, and only if there is a connection.
- **Network ACL**, "_parse_network_acl(raw)": all fields, with `id` in place of `NetworkAclId` and `rules` in place of `Entries`; `name` (`get_name`); ARN: `vpc`, `OwnerId`, `network-acl`. `rules`: `ingress` and `egress`, each `{RuleNumber: rule}` in the order of AWS.
  A rule has `RuleAction`, `CidrBlock` (or `Ipv6CidrBlock` if that is missing), `protocol` (the name in `PROTOCOLS`), and `port_range`: `1-65535` without `PortRange`; otherwise `from-to`, where a `From` of 0 is 1 and a `To` of 0 is 65535, and one number (not text) if both are equal.

## 6. Names

| File in `piarun/providers/aws/resources/` | There | Missing |
|---|---|---|
| `vpc/protocols.py` | – | `PROTOCOLS`: `{'6': 'TCP', …}` |
| `ec2/icmp_types.py` | – | `ICMP_TYPES`: `{'8': 'Echo', …}` |
| `ec2/cidr_names.py` | – | `CidrNames` |

`tests/contract/test_aws_network_acls.py` compares the first two with the names that reports have had, by a digest, and `test_aws_cidr_names.py` describes the third.

- **`PROTOCOLS`** and **`ICMP_TYPES`** take their names from the registries of IANA, [protocol numbers](https://www.iana.org/assignments/protocol-numbers/) (column "Keyword") and [ICMP parameters](https://www.iana.org/assignments/icmp-parameters/) (column "Name" of the types).
  Keys are numbers as text, in the order of the numbers, and `-1` is `ALL` in both. Write them compactly, but so that a reader can check them against the registry. A comment names the registry and says that the names are older than today's registry on purpose, because reports and rules use them.
- Names that stay although IANA has changed them. Protocols: 13 `ARGUS`, 53 `SWIPE`, 55 `MOBILE`, 84 `IPTM`, 95 `MICP`, 122 `SM` (without the note "deprecated"). ICMP: 10 `Router Selection`, 1, 2, 7 and 44–252 `Unassigned`, 19 `Reserved (for Security)`, 20–29 `Reserved (for Robustness Experiment)`,
  253 and 254 `RFC3692-style Experiment 1` and `RFC3692-style Experiment 2`.
- Numbers without a name are not in the lists: protocols 61, 63, 68, 99, 114 and 143–255, and the ICMP type 255. They raise a `KeyError` today, which loses the list from there on, with a gap. That is an open question for the owner; keep it.
- **`CidrNames(ranges, key)`**: `ranges` are entries with `ip_prefix` and their name under `key`. `of(cidr)` returns `All` for `0.0.0.0/0`, otherwise the name of the first range that contains the network, without spaces around it, or `Unknown CIDR`. A network can have bits behind its mask, and an IPv6 network is in no IPv4 range.
  A range without `key` is an error only when its name is needed.
  `add_to(port)` replaces `cidrs` of an entry of `ports` by `[{'CIDR': …, 'CIDRName': …}]`; a member can be text or an entry with `CIDR`; an entry without `cidrs` stays as it is. The list of AWS has thousands of ranges and an account many repeated networks, so remember answers, in the object only.
- **`ScoutSuite/data/aws/ip-ranges/aws-in-ec2.json` and `aws-in-us.json`** are lists that choose from another one: an object with `source`, here `aws/ip-ranges/aws.json`, and `conditions`, `"and"` followed by each `[field, operator, value]` that an entry must meet.
  The first chooses the ranges whose `service` is (`equal`) `EC2`, the second those whose `region` matches (`match`, with a list of patterns) `us-.*`. Rules and users name these paths, so they stay. `aws.json` is what AWS publishes and stays as it is.

## 7. Repairs

Approved by the owner on 2026-12-26 for X-45 and X-50 to X-57 in [DISAGREEMENTS](../../docs/pci/PCI-02/DISAGREEMENTS.md), apart from X-53, which is repaired. This section comes before the sections above where they say otherwise. The tests name the ID. Nothing that is unknown may look clean, and every failure still has its gap.

- **X-54, `pages.py`, for every service:** if any error comes after at least one page was read, the lists are `IncompleteList`s of the pages before it, with a gap and a message. A refusal, a timeout and a malformed page keep their reasons. For another error the reason is the operation as AWS writes it and the code, as `record_listing_failure` makes it:
  `DescribeVolumesThrottling`; the service is the one that was asked. The name of the operation comes from `client.meta.method_to_api_mapping`, or from the name of the method if that has no entry (`describe_things`: `DescribeThings`). If the first page fails with another error, that is raised, as now.
- **X-54, lists of `every_page` in EC2** (VPCs, subnets, images): the same, but the gap has the operation also after a refusal, as now: `DescribeSubnetsAccessDenied`. `every_page` itself stays as it is, because its other callers need a whole list or none.
- **X-45, `get_vpcs(region)`:** if the list is incomplete, the VPCs that are missing in it are added by their ID, as `{'VpcId': …}`. Every VPC has a security group that nobody can delete, so the IDs are the `VpcId`s of `DescribeSecurityGroups` without a filter, in the order in which they first appear. The result stays an `IncompleteList`.
  If that request fails too, it has its own gap and message (operation `DescribeSecurityGroups`, as for the list of one VPC). It is not sent if the list of VPCs is complete. `Vpcs` reads such an entry: `cidr_block`, `default`, `state` and `owner_id` are `None`, the name is the ID.
- **X-50:** a protocol or ICMP type without a name has its number, as text.
- **X-51, `get_connections(region)`:** every page. The SDK has no paginator for it; `nextToken` is the name in request and answer. After a failure the connections before it stay, in an `IncompleteList`, with the gap as now. A token that comes twice in a row is such a failure (`DescribeConnectionsError`).
- **X-52:** a listener without `Port` has its `ListenerArn` as its ID.
- **X-55:** `get_ebs_encryption` and `get_ebs_default_encryption_key` leave a gap with the operation (`GetEbsEncryptionByDefault`, `GetEbsDefaultKmsKeyId`) and the Region besides the message. A setting without an answer, or whose answer lacks the field, is `None`, and the others are still read.
- **X-57:** the name of a network interface comes from its `TagSet`. All fields stay as they are; there is no new field `Tags`.
- **X-56, user data** (`user_data_text.py`, and changes in `ec2_user_data.py` and `resources/ec2/user_data.py`):
  1. The content is what the Base64 of AWS holds, as in section 4.
  2. Content that begins with the mark of gzip is decompressed, wherever it appears: before or after the second decoding. Every stream that follows directly counts, not only the first. Bytes after the streams are ignored. A first stream that is broken is an error; the bytes of a later one stay in the text, which makes it unreadable.
     Content that unpacks to more than 16 MiB is an error, and more than about 100 streams are unreadable, because whoever may start an instance chooses it.
  3. A second Base64 counts only if it is strictly Base64 apart from line breaks, and if its content is compressed, or readable UTF-8, or readable Latin-1 with white space in it. Otherwise the text stays as it is: `password` and `echo` are Base64 by chance.
  4. Text is UTF-8, or else Latin-1. It is readable if it has no control characters other than tab, line feed, form feed, carriage return and escape. Control characters are U+0000 to U+001F and U+007F to U+009F.
  5. Text that is not readable has the status `undecodable`, without a message, but it is still searched: `get_instance_user_data_evidence` returns it with the status, and `user_data_evidence` reports what the detector finds in it. With a finding `user_data_secret_status` is `detected`, otherwise `unknown`, never `none`.
     Format, size and number of lines stay `None`, as for every text that is not `present`.
- **What follows from a VPC that is known only by its ID:** `default_vpc_gateway_inventory_status` is `unknown`, and so is `flow_log_status` if the VPC has no working log, because it can be a shared one whose logs only its owner sees.
- **A Gateway Load Balancer** without `DNSName` or `Scheme` is no part of the attack surface (`provider.py`).
