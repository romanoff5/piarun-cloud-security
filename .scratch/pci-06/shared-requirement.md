# Requirements for the shared conditions and display filters

[Ticket 108](../pci-01r/issues/108-shared-conditions.md), 2026-12-30. For the writer, with the [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md) and [RULE-FORMAT.md](../../docs/pci/RULE-FORMAT.md). The specifier has read the inherited files. Nothing here quotes or describes an inherited text.

## What to write

- **Ten condition files** in `conditions/`. Each is an object with the one field `conditions`. Rules include them with `_INCLUDE_`. They have no texts.
- **Five display filters** in `filters/`. A filter has the form of a rule, but it lists resources in the report and says nothing about safety. "Listed" below is what "insecure" is for a rule. Write `description` and `conditions`; `given/108/filters/` has the other fields. The description names what is listed, up to 60 characters, and is no warning.
- The file names stay. If a further condition file avoids a repetition, add it, with a name that says what it asks. An included file can include another one and pass names on to it.
- For every file: "met" / "listed", "not met" / "not listed" and "unknown" have to come out as written here. **An entry without a value (`null`) and an absent entry are different things** wherever a table names both.
- No question that the table does not need.

Short names for paths:

| Name | Path |
|---|---|
| GROUP | `ec2.regions.id.vpcs.id.security_groups.id` |
| DIRECTION | GROUP`.rules.id`, by its name: `ingress` or `egress` |
| PROTOCOL | DIRECTION`.protocols.id`, by its name: `TCP`, `UDP`, `ICMP`, a number, or `ALL` |
| PORTS | PROTOCOL`.ports.id`, by its name: `443`, `8000-8080`, `0-65535`, `N/A` |
| INTERFACE | `ec2.regions.id.vpcs.id.instances.id.network_interfaces.id` |
| STATEMENT | One statement of a policy. The text `_STATEMENT_` stands for its path; whoever includes the file replaces it |

## Conditions

### 1. `cidr-is-all.json`

| | |
|---|---|
| Item | `this`: one network of a permission of a security group, a text such as `10.0.0.0/8` |
| Met | The network is all of IPv4 or all of IPv6, or it is needed by a group of networks of the same permission that together is all of one of them |
| Not met | Any other network |
| Unknown | No network |
| Ours | The question about the group is our own and stays as it is in `given/108/conditions/`. A network that alone is everything has to be met also where the permission of a security group is not there |

### 2. `ec2-security-group-in-use.json` and 3. `ec2-security-group-not-used.json`

| | In use | Not used |
|---|---|---|
| Field | GROUP has an entry `used_by` if something uses the group | The same |
| Met | The entry is there, also without a value | The entry is absent |
| Not met | The entry is absent | The entry is there, also without a value |

### 4. `instance-with-public-ip.json`

| | |
|---|---|
| Item | INTERFACE |
| Field | `Association.PublicIp`: text. `Association` is absent if the interface has no public address |
| Met | There is a public address |
| Not met | `Association` or `PublicIp` is absent or has no value |

### 5. `instance-with-open-nacls.json`

| | |
|---|---|
| Item | INTERFACE, with the field `SubnetId`: the name of its subnet |
| Where to look | The VPC in the service `vpc`: `vpc.regions.<Region>.vpcs.<VPC>`, with **the Region and the VPC of this interface**. There, `subnets.<name of the subnet>.network_acl` is the name of the network ACL, and `network_acls.<that name>` the network ACL |
| Field | `allow_all_ingress_traffic` of the network ACL: the number of the rule that lets everything in, or `0` if there is none |
| Met | The number is not `0` |
| Not met | It is `0`, or the interface has no entry `SubnetId` |
| Unknown | The subnet, its network ACL or the number is not there |
| Note | See point 8 of the guide. `id` in a path to another service means all of its entries and not the one of this item |

### 6. `ip-not-in-private-space.json`

| | |
|---|---|
| Item | `this`: one network, a text |
| Met | The network does not lie in one of the three private ranges of [RFC 1918](https://www.rfc-editor.org/rfc/rfc1918), section 3. A network of IPv6 is met |
| Not met | The whole network lies in one of them |
| Unknown | No network, or a text that is none |

### 7. `policy-statement-any-principal.json`

| | |
|---|---|
| Field | `Principal` of STATEMENT: a text, a list, or an object whose entry `AWS` is a text or a list |
| Met | `*` is the principal, or it is an element of the list, or the same for the entry `AWS` |
| Not met | Any other text or list. An object without an entry `AWS` in any case of the letters, also if it has an entry `*` |
| Unknown | `Principal` is absent or without a value; the entry `AWS` has no value, or it is written in another case than `AWS` |

### 8. `policy-statement-any-resource.json`

| | |
|---|---|
| Field | `Resource` of STATEMENT: a text or a list |
| Met | One element is `*`, or it ends with `/*` |
| Not met | No element is like that, or the statement has no entry `Resource` |
| Unknown | The entry `Resource` has no value |

### 9. `policy-statement-poor-condition.json`

Says whether the `Condition` of a policy statement gives **no** sign that it limits who can use the statement. Source of the names: [global condition keys](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_condition-keys.html), [condition operators](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_condition_operators.html).
`Condition` is an object: for each operator an object with the condition keys.

| | |
|---|---|
| Not met | A: `Condition` has an entry for an ARN operator, whatever is in it: `ArnEquals`, `ArnLike`, and both with `ForAnyValue:` in front. B: one of the text operators has one of the keys below, in any case of the letters |
| Text operators | `StringEquals`, `StringEqualsIgnoreCase`, `StringLike`, and the three with `ForAnyValue:` in front. Their own names count exactly as written |
| Keys | `aws:`: `CalledVia`, `CalledViaFirst`, `CalledViaLast`, `PrincipalAccount`, `PrincipalArn`, `PrincipalOrgID`, `PrincipalOrgPaths`, `PrincipalServiceName`, `PrincipalServiceNamesList`, `ResourceTag`, `SourceAccount`, `SourceArn`, `SourceIdentity`, `SourceOwner`, `ViaAWSService`. `iam:PassedToService`. `kms:CallerAccount`, `kms:ViaService` |
| Met | The statement has no entry `Condition`, or neither A nor B is the case |
| Unknown | `Condition` is there without a value. Or a text operator is there without a value, and nothing else decides |
| Note | The keys and operators stay as they are, also where AWS has others. This file is replaced in most rules later (decision C) |

### 10. `security-group-opens-all-ports.json`

| | |
|---|---|
| Item | An entry below PORTS |
| Met | DIRECTION is `ingress`, and PORTS is `0-65535` or `1-65535`, or PROTOCOL is `ALL` |
| Not met | Anything else |

## Filters

### 11. `ec2-instance-with-open-nacls.json`

| | |
|---|---|
| Item | INTERFACE |
| Listed | The interface has a public address, and the network ACL of its subnet lets everything in. Use files 4 and 5 |
| Not listed | One of the two is not so |
| Limit | Other rules of the network ACL and the security groups are not looked at |

### 12. `ec2-security-group-with-public-cidr-grant.json`

| | |
|---|---|
| Item | `this`: one network that a security group lets in |
| Listed | The network does not lie in `10.0.0.0/8`, `172.16.0.0/16` or `192.168.0.0/24` |
| Not listed | The whole network lies in one of them |
| Unknown | No network, or a text that is none |
| Limit | The second and third range are smaller than those of RFC 1918. This is a known fault and stays for now, so file 6 does not fit here |

### 13. `iam-role-for-aws-account.json`

| | |
|---|---|
| Item | One statement of the trust policy of a role |
| Fields | `Effect`; `Principal`, with an entry `AWS` for accounts and identities |
| Arguments | `_ARG_0_`: `same` or `cross`, for the description. `_ARG_1_`: the operator that compares the principals with the own account, `isSameAccount` or `isCrossAccount` |
| Listed | `Effect` is `Allow`, the statement covers the action `sts:AssumeRole`, `Principal` has an entry `AWS`, and the operator `_ARG_1_` says yes for this entry and the number of the assessed account |
| Not listed | One of these is not so |
| Unknown | One has no value, and no other one decides |

### 14. `iam-role-for-service.json`

| | |
|---|---|
| Item, fields | As 13, with the entry `Service` of `Principal`: a text such as `ec2.amazonaws.com` |
| Arguments | `_ARG_0_`: name of the service for the description, `EC2` or `Lambda`. `_ARG_1_`: its principal |
| Listed | `Effect` is `Allow`, the statement covers `sts:AssumeRole`, `Principal` has an entry `Service`, and this is the text `_ARG_1_` |
| Not listed | One of these is not so. **A list of services is not listed**, also if the service is in it. This is a known fault and stays for now |
| Unknown | One has no value, and no other one decides |

### 15. `s3-bucket-website-enabled.json`

| | |
|---|---|
| Item | A bucket, `s3.buckets.id` |
| Field | `web_hosting_enabled`: Boolean |
| Listed | `true` |
| Not listed | `false`, or the bucket has no such entry |
| Unknown | The entry has no value |
