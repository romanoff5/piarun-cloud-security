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
