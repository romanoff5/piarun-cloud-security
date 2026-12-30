# Requirements for the rules about network services

[Ticket 34](../pci-01r/issues/34-rules-network.md), 2026-12-30. For the writer, with the [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md) and [RULE-FORMAT.md](../../docs/pci/RULE-FORMAT.md). The specifier has read the inherited rules. Nothing here quotes or describes an inherited text.

- `given/34/<file>.json` has the fields that stay, because they are ours or are data. A given remediation, rationale or condition stays word for word, and the new texts have to fit it. Whoever finds that a source contradicts it writes that in the notes.
- Of the 47 files, two are retired and one is an [accepted sample](samples.md), `ec2-security-group-opens-known-port-to-all`. The other 44 come in five batches: EC2 and CloudFront, load balancers and Route 53, security groups, VPC, and the rules whose answers the owner repaired.
- Write every one of `description`, `rationale`, `remediation`, `references` and `conditions` that is not given.
- **Unknown** means: nobody can tell, and it is neither secure nor insecure. "No value" is an absent entry and also `null`.
- "Level" is the level that counts after this ticket, so write the text for it.
- The conditions of today and of tomorrow give the same outcome for every item, unless a table names a decision of the owner.

## Batch 1: EC2 and CloudFront

### One field that is true or false

Insecure is the named value, secure the opposite one, unknown no value.

| File | Item | Field, insecure | Level | What the text has to say, and its limit | Source |
|---|---|---|---|---|---|
| `ec2-ami-public` | An image that the account owns, `ec2.regions.id.images.id` | `Public` is `true` | danger, `D-LEAK` | Every AWS account can start an instance from the image and read what is stored in it. An image can be public on purpose. The rule does not look into it | https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/sharingamis-intro.html |
| `ec2-ebs-snapshot-public` | A snapshot of the account, `ec2.regions.id.snapshots.id` | `public` is `true` | danger, `D-LEAK` | Every AWS account can create a volume from the snapshot, and so read or copy the data. The rule does not know what is in it, nor whether somebody did it | https://docs.aws.amazon.com/ebs/latest/userguide/ebs-modifying-snapshot-permissions.html |
| `ec2-ebs-snapshot-not-encrypted` | A snapshot | `encrypted` is `false` | **warning**, `W-LAYER`: today danger, changed with this ticket | Whoever gets the snapshot needs no permission for a key to read it. Alone it gives nobody access. Read in the source what sharing means for an encrypted one | https://docs.aws.amazon.com/ebs/latest/userguide/ebs-encryption.html |
| `ec2-ebs-volume-not-encrypted` | A volume, `ec2.regions.id.volumes.id` | `Encrypted` is `false` | **warning**, `W-LAYER`: today danger, changed with this ticket | As for snapshots, which are made from the volume and are not encrypted either. Software inside of the instance can encrypt; the rule does not see that | As above |
| `ec2-ebs-default-encryption-disabled` | The settings of a Region, `ec2.regions.id.regional_settings.id` | `ebs_encryption_default` is `false` | warning, `W-LAYER` | New volumes of this Region, and copies of snapshots, are encrypted only if the request asks for it. Volumes that exist are not affected. The remediation is to be written too: what does the setting change, and what not | https://docs.aws.amazon.com/ebs/latest/userguide/encryption-by-default.html |

### `ec2-instance-type`

| | |
|---|---|
| Item | An instance, `ec2.regions.id.vpcs.id.instances.id` |
| Field | `InstanceType`, a text. Argument 0 is the type to look for, in our rulesets `t2.micro` |
| Insecure | The type equals the argument |
| Secure | Another type |
| Unknown | No value |
| Level | **review**, `R-INTENT`: today warning, changed with this ticket. An organization that does not want a type can find it with this rule. Nothing is wrong with the type as such |
| Write | The remediation too. A change of the type needs a stop of the instance: read in the source what changes with it |
| Limit | The rule does not know why the organization chose the type, nor which types it permits |
| Source | https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/instance-types.html, https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-instance-resize.html |

### `ec2-instance-with-public-ip`

| | |
|---|---|
| Item | A network interface of an instance, `ec2.regions.id.vpcs.id.instances.id.network_interfaces.id`. The report shows the instance around it |
| Field | `Association`: an object, only there if AWS gave the interface a public address. `Association.PublicIp`: the public IPv4 address |
| Insecure | `Association.PublicIp` has a value |
| Secure | It has none, or there is no `Association` |
| Unknown | Never by the condition |
| Level | warning, `W-BROAD` |
| Write | The remediation too |
| Limit | A public address alone lets nobody in: a route to an internet gateway and rules of the security group and the network ACL have to let the traffic pass. The rule does not look at them, and not at IPv6 |
| Source | https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/using-instance-addressing.html, https://docs.aws.amazon.com/vpc/latest/userguide/VPC_Internet_Gateway.html |

### `ec2-instance-with-user-data-secrets`

Only the title is missing; the rest is ours. `user_data_secret_status` is `detected` if the scan found a text in the user data of the instance that looks like a credential. So the title says "looks like" or something of that kind. Level: danger, `D-LEAK`.

### CloudFront

The item is a distribution, `cloudfront.distributions.id`. Conditions and remediations are given.

| File | Insecure | Level | What the text has to say, and its limit | Source |
|---|---|---|---|---|
| `cloudfront-distribution-cleartext-origin` | One of the custom origins has the protocol policy `http-only` or `match-viewer` | warning, `W-LAYER` | Between CloudFront and the origin, requests travel unencrypted: always, or if the viewer used HTTP. The title has to be true for both. It concerns the way behind CloudFront, not that of the viewer | https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/using-https-cloudfront-to-custom-origin.html |
| `cloudfront-distribution-insecure-origin` | `viewer_certificate.MinimumProtocolVersion` is SSLv3, TLSv1, TLSv1_2016 or TLSv1.1_2016 | warning, `W-LAYER` | **The name of the file is misleading: the rule is about viewers, not about the origin.** Viewers may connect with outdated versions of the protocol. Modern browsers do not use them on their own | https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/secure-connections-supported-viewer-protocols-ciphers.html |
| `cloudfront-distribution-insufficient-viewer-security` | `viewer_certificate.CloudFrontDefaultCertificate` is `true` | warning, `W-LAYER` | With the certificate of CloudFront for `*.cloudfront.net`, nobody can choose the minimum version of the protocol; read in the source which one counts then. The certificate itself is valid. Can be reported together with the rule above | https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/cnames-and-https-requirements.html, and the page above |

## Batch 2: load balancers and Route 53

Two rules of this group needed a decision of the owner and are in batch 5: `elb-listener-allowing-cleartext` ([X-105](../../docs/pci/PCI-02/DISAGREEMENTS.md)) and `route53-domain-transferlock-not-authorized` ([X-104](../../docs/pci/PCI-02/DISAGREEMENTS.md)).

### One value

Unknown is no value, unless the table says something else.

| File | Item | Insecure | Secure | Level | What the text has to say, and its limit | Source |
|---|---|---|---|---|---|---|
| `elb-no-access-logs` | A Classic Load Balancer, `elb.regions.id.vpcs.id.elbs.id` | `attributes.AccessLog.Enabled` is `false` | `true` | warning, `W-WATCH` | Nobody can read later who sent which request. The rule does not check whether the logs arrive or are kept | https://docs.aws.amazon.com/elasticloadbalancing/latest/classic/access-log-collection.html |
| `route53-domain-no-autorenew` | A registered domain, `route53.regions.id.domains.id` | `auto_renew` is `false` | `true` | danger, `D-LOSS` | The registration ends at its date if nobody renews it, and others can register the name later. A domain can be left to expire on purpose | https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/domain-renew.html |
| `route53-domain-no-transferlock` | As above | `transfer_lock` is `false` | `true` | danger, `D-LOSS` | Nothing holds back a transfer to another registrar at the registry. Whoever wants one still needs the authorization code. Not every top-level domain has a lock; another rule names those | https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/domain-lock.html |

### Attributes of a load balancer

The item is one attribute, `elbv2.regions.id.vpcs.id.lbs.id.attributes.id`, with two texts: `Key` and `Value`. The values are the texts `true` and `false`, no Booleans. The load balancer is around the attribute, and its kind is `elbv2.regions.id.vpcs.id.lbs.id.Type` with the values `application`, `network` and `gateway`.

| File | Insecure | Secure | Level | What the text has to say, and its limit | Source |
|---|---|---|---|---|---|
| `elbv2-http-request-smuggling` | `Key` is `routing.http.drop_invalid_header_fields.enabled` and `Value` is `false` | Every other attribute, and this one with `true` | **warning**, `W-LAYER`: today danger, changed with this ticket | The load balancer passes on header fields whose names are not valid. If it and the application read such a request differently, somebody could hide a request in another one. Only Application Load Balancers have the attribute. Nothing says that the application is vulnerable | https://docs.aws.amazon.com/elasticloadbalancing/latest/application/application-load-balancers.html |
| `elbv2-no-deletion-protection` | `Key` is `deletion_protection.enabled` and `Value` is `false` | Every other attribute, and this one with `true` | warning, `W-RECOVER` | One request deletes the load balancer. A deleted one is not restored: a new one has another DNS name | https://docs.aws.amazon.com/elasticloadbalancing/latest/application/application-load-balancers.html |
| `elbv2-no-access-logs` | `Key` is `access_logs.s3.enabled`, `Value` is `false`, and the load balancer is an `application` one, or a `network` one with a TLS listener | Every other attribute, this one with `true`, and a `network` one without a TLS listener, because AWS writes logs for TLS connections only there | warning, `W-WATCH` | Nobody can read later who sent which request. The rule does not check whether the logs arrive or are kept | https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-access-logs.html, https://docs.aws.amazon.com/elasticloadbalancing/latest/network/load-balancer-access-logs.html |

The protocols of the listeners are a list, `listener_protocols`, at the load balancer. A path that ends with a key of a list in the middle needs the form for the current load balancer: `elbv2.regions.id.vpcs.id.lbs._GET_VALUE_AT_(elbv2.regions.id.vpcs.id.lbs.id).listener_protocols`, see "Dynamic paths" in the rule format.

### `elbv2-listener-allowing-cleartext`

| | |
|---|---|
| Item | A listener, `elbv2.regions.id.vpcs.id.lbs.id.listeners.id` |
| Fields | `Protocol`: `HTTP`, `HTTPS`, `TCP`, `TLS`, `UDP`, `TCP_UDP` and others. `DefaultActions`: a list of objects. A redirect is `{'Type': 'redirect', 'RedirectConfig': {'Protocol': 'HTTPS', 'Port': '443', …}}`, and `Protocol` can also be `HTTP` or `#{protocol}`, the one of the request |
| Insecure | `Protocol` is `HTTP`, and the default actions have no redirect, or have none that goes to HTTPS |
| Secure | `HTTP` with a redirect to HTTPS, and every other protocol |
| Unknown | `Protocol` has no value. For HTTP, `DefaultActions` without a value counts as no redirect, so it is insecure |
| Level | danger, `D-LEAK` |
| Limit | Only the default action is asked, not the other rules of the listener. A listener with TCP or UDP is no finding, although the load balancer does not encrypt there: it cannot tell what travels in the connection |
| Source | https://docs.aws.amazon.com/elasticloadbalancing/latest/application/create-https-listener.html, https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-listeners.html |

### TLS policies

Only a part of the text is missing, see `given/34/`. `elb-older-ssl-policy` becomes **warning** with this ticket, `W-LAYER`; `elbv2-older-ssl-policy` stays warning. Read in the sources which versions the policies permit: https://docs.aws.amazon.com/elasticloadbalancing/latest/classic/elb-security-policy-table.html, https://docs.aws.amazon.com/elasticloadbalancing/latest/application/describe-ssl-policies.html.

## Batch 3: security groups and instance types

Three rules needed a decision of the owner and are in batch 5: `ec2-instance-types` ([X-83](../../docs/pci/PCI-02/DISAGREEMENTS.md)), `ec2-security-group-whitelists-non-elastic-ips` ([X-84](../../docs/pci/PCI-02/DISAGREEMENTS.md)) and `ec2-security-group-opens-port-to-all` ([X-107](../../docs/pci/PCI-02/DISAGREEMENTS.md)).

### How a security group looks in the data

`GROUP` stands for `ec2.regions.id.vpcs.id.security_groups.id`. Write the path in full.

| Path | Meaning |
|---|---|
| `GROUP.name` | The name. The default group of a VPC is called `default`, and nobody else can use this name |
| `GROUP.used_by` | An object, only there if something that was read uses the group |
| `GROUP.is_default_configuration` | `true` if the group still allows what AWS allows in a new default group: everything out, and everything from its own members. Other rules can have been added |
| `GROUP.usage_inventory_status` | `failed` if a service that could use the group was not read, otherwise `complete` |
| `GROUP.rules.id` | The direction. Its **key** is `ingress` or `egress`; asked with the path, not with a field |
| `GROUP.rules.id.protocols` | An object with the protocols as keys: `ALL`, `TCP`, `UDP`, `ICMP`, `ICMPV6`, or the number of another one. Empty if the direction has no rule |
| `GROUP.rules.id.protocols.id.ports.id` | The key is a text: one port `443`, a range `8000-8100`, or `1-65535` if AWS names no ports |
| `….ports.id.cidrs.id.CIDR` | A network that is let in, or out |
| `….ports.id.security_groups.id.GroupId` | A group whose members are let in, or out |

Three conditions are shared files of the product, written anew already. Use them with `["_INCLUDE_(conditions/<file>)", "", ""]`:

| File | Met if |
|---|---|
| `cidr-is-all.json` | The network, the item of the rule, is all of IPv4 or IPv6, or a part of a group of networks of the same permission that together is |
| `security-group-opens-all-ports.json` | The direction is `ingress`, and the protocol is `ALL` or the ports are all ports |
| `ip-not-in-private-space.json` | The network, the item of the rule, is not inside of one of the private ranges of IPv4 |

### Rules about ports

Sources for all: https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html, https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/security-group-rules-reference.html.

| File | Item | Insecure | Level | What the text has to say, and its limit |
|---|---|---|---|---|
| `ec2-security-group-opens-all-ports-to-all` | A network, `….cidrs.id.CIDR` | The network is all addresses, and the permission is for all ports | danger, `D-OPEN` | Everybody can try every service behind the group |
| `ec2-security-group-opens-all-ports-to-self` | An entry of `….ports.id.security_groups.id` | The permission is for all ports, and `GroupId` is the ID of the group itself, `_GET_VALUE_AT_(GROUP)` | warning, `W-BROAD` | Whoever takes over one member can try every port of the others. AWS writes such a rule into a new default group |
| `ec2-security-group-opens-all-ports` | The ports, `….ports.id` | The permission is for all ports | warning, `W-BROAD` | For any source, also a narrow one. The text must not say that everybody has access |
| `ec2-security-group-opens-port-range` | The ports, `….ports.id` | The direction is `ingress`, the protocol is `ALL`, `TCP` or `UDP`, and the key begins with a range such as `8000-8100`, but is neither `0-65535` nor `1-65535` | warning, `W-BROAD` | Ports are open that perhaps nobody needs. Some services need a range |
| `ec2-security-group-opens-plaintext-port` | The ports, `….ports.id`, conditions given | A port of a protocol without encryption is let in. Arguments: 0 its name, such as FTP or Telnet, 1 `TCP`, 2 the port | danger, `D-LEAK` | The protocol sends passwords and data as plain text. From any source, also a narrow one. The rule knows the port only, not what listens there |
| `ec2-security-group-opens-icmp-to-all` | A network, `….cidrs.id.CIDR`, conditions given | ICMP is let in from all addresses, or ICMPv6 from all IPv6 addresses | warning, `W-LAYER` | Everybody can find out which addresses answer, and learn about the network. ICMP has uses that connections need: read which |

A path that is unknown to the item gives unknown. For every other item the answer is secure.

### Rules about the group

| File | Item | Insecure | Unknown | Level | What the text has to say, and its limit | Source |
|---|---|---|---|---|---|---|
| `ec2-default-security-group-in-use` | A group, `GROUP` | It is called `default`, `used_by` is there, and `is_default_configuration` is `true` | The first two hold, and the third has no value | warning, `W-BROAD` | Resources get this group if nobody names another one. All its members can reach each other on every port | https://docs.aws.amazon.com/vpc/latest/userguide/default-security-group.html |
| `ec2-default-security-group-with-rules` | A direction, `GROUP.rules.id` | The group is called `default`, `protocols` of this direction is not empty, and `is_default_configuration` is `true`. `protocols` without a value counts as not empty | As above | warning, `W-BROAD` | A finding for each direction. Nobody can delete the group, but its rules can be removed. Whether something uses it is not asked here | As above |
| `ec2-unused-security-group` | A group, conditions given | Nothing that was read uses it, it is no default group, and every service that could use it was read | | warning, `W-LEFT` | A forgotten group is easily attached again with its old rules. Launch templates and other uses that the scan does not read are not seen | https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html |

The remediation of the first two is to be written too: move the resources to a group of their own first, and then remove the rules, not the other way round.

### Rules about known networks

The item is a network, `….cidrs.id.CIDR`. Two lists are there: the ranges of AWS, `_IP_RANGES_FROM_FILE_(aws/ip-ranges/aws.json, [])`, and the ranges that the user of the scanner gave with an option, `_IP_RANGES_FROM_FILE_(ip-ranges-from-args, [])`. The second one is empty if nobody gave the option. "Inside" means that the whole network lies in one range.

| File | Insecure | Level | What the text has to say, and its limit |
|---|---|---|---|
| `ec2-security-group-whitelists-aws` | Inside of a range of AWS | **warning**, `W-BROAD`: today danger, changed with this ticket | Other customers of AWS get addresses from these ranges, so the rule trusts strangers too. An address of one's own is reported as well |
| `ec2-security-group-whitelists-unknown-aws` | Inside of a range of AWS, and not inside of a range that the user gave | **warning**, as above | As above, but known addresses are left out |
| `ec2-security-group-whitelists-unknown-cidrs` | Neither `0.0.0.0/0` nor `::/0`, not inside of a range of AWS, not inside of one that the user gave, and not private | **warning**, as above | Somebody trusts a public network that the user did not name. It can be right: then the list of the user lacks it. All addresses are reported by other rules |

Say in all three that the list of AWS changes and that the scanner uses a copy, without a date. Sources: https://docs.aws.amazon.com/vpc/latest/userguide/aws-ip-ranges.html, https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/security-group-rules.html. Remediations to write: for the last two.

## Batch 4: VPC

### How a network ACL looks in the data

`ACL` stands for `vpc.regions.id.vpcs.id.network_acls.id` and `SUBNET` for `vpc.regions.id.vpcs.id.subnets.id`. Write the path in full. The rules with two arguments run twice: argument 0 is `ingress` or `egress`, argument 1 is `source` or `destination`. The title has to be right for both.

| Path | Meaning |
|---|---|
| `ACL.allow_all__ARG_0__traffic` | The number of the rule that lets everything pass in this direction, for IPv4 or IPv6, or 0 if there is none |
| `ACL.use_default__ARG_0__rules` | `true` if the ACL has the rules of a new default ACL in this direction: rule 100 lets everything pass |
| `ACL.IsDefault`, `ACL.Associations` | Whether it is the default ACL of the VPC; the list of its subnets |
| `SUBNET.network_acl` | The ID of the ACL of the subnet. Its fields: `vpc.regions.id.vpcs.id.network_acls._GET_VALUE_AT_(vpc.regions.id.vpcs.id.subnets.id.network_acl).…` |

| File | Item | Insecure | Unknown | Level | What the text has to say, and its limit | Source |
|---|---|---|---|---|---|---|
| `vpc-custom-network-acls-allow-all` | `ACL` | `allow_all__ARG_0__traffic` is not `0`, and `use_default__ARG_0__rules` is `false` | The first holds, the second has no value | warning, `W-LAYER` | Somebody configured the ACL, and it still stops nothing in this direction. Security groups still count | https://docs.aws.amazon.com/vpc/latest/userguide/nacl-rules.html |
| `vpc-default-network-acls-allow-all` | `ACL` | The first is not `0`, and the second is `true` | As above | warning, `W-LAYER` | As above, with the rules that AWS writes. An ACL that is not the default one can have them too | As above |
| `vpc-subnet-with-bad-acls` | `SUBNET`, conditions given | The ACL of the subnet lets everything pass | | warning, `W-LAYER` | As above, seen from the subnet | As above |
| `vpc-subnet-with-default-acls` | `SUBNET` | `use_default__ARG_0__rules` of its ACL is `true` | The subnet has no known ACL, or the field has no value | warning, `W-LAYER` | As above. The remediation is to be written too; an ACL is stateless, so answers need rules of their own | https://docs.aws.amazon.com/vpc/latest/userguide/default-network-acl.html |
| `vpc-network-acl-not-used` | `ACL` | `IsDefault` is `false`, and `Associations` is an empty list | One of the two has no value, also if it is absent | warning, `W-LEFT` | The rules do nothing now. Whoever attaches the ACL later gets old rules | https://docs.aws.amazon.com/vpc/latest/userguide/vpc-network-acls.html |
| `vpc-subnet-without-flow-log` | `SUBNET`, conditions given | No flow log is there for the subnet or its VPC, and the flow logs of the Region were read | | warning, `W-WATCH` | Nobody can look up later which connections there were. The rule does not check whether the log delivers, and which traffic it records | https://docs.aws.amazon.com/vpc/latest/userguide/flow-logs.html |
| `vpc-routing-tables-with-peering` | A peering connection. Only what `given/34/` lacks | | | warning, `W-BROAD` | | https://docs.aws.amazon.com/vpc/latest/peering/vpc-peering-routing.html |

For `allow_all__ARG_0__traffic`, a missing value counts as "not `0`". A condition cannot ask for that here, and another check of the product makes the item unknown.

## Batch 5: five rules with repaired answers

The owner decided on 2026-12-30 (E-85) that these rules give other answers than before. The tables count, not the answers of today.

### `ec2-instance-types` (X-83)

| | |
|---|---|
| Item | An instance, `ec2.regions.id.vpcs.id.instances.id` |
| Field | `InstanceType`, a text. Argument 0 is a name for the list, in our rulesets `beefy`; argument 1 is a **list** of types, there `g3.4xlarge`, `g3.8xlarge` and `g3.16xlarge` |
| Insecure | The type is one of the list |
| Secure | Another type |
| Unknown | No value |
| Level | **review**, `R-INTENT`: today warning |
| Write | The remediation too. As for `ec2-instance-type`, but for a list: say in the title that the type is on a list, and name argument 0. Argument 1 can stand in the text, and shows as `['g3.4xlarge', 'g3.8xlarge', 'g3.16xlarge']` |
| Source | As for `ec2-instance-type` |

### `ec2-security-group-whitelists-non-elastic-ips` (X-84)

| | |
|---|---|
| Item | A network, `ec2.regions.id.vpcs.id.security_groups.id.rules.id.protocols.id.ports.id.cidrs.id.CIDR`. The path is new and given |
| Fields | The network itself, and the ranges that the user gave with an option. Each of them says with `is_elastic` whether it is an Elastic IP address. Those that are none: `_IP_RANGES_FROM_FILE_(ip-ranges-from-args, [["is_elastic", "false", ""]])`; inside of a JSON text the quotation marks are escaped |
| Insecure | The network is inside of a range of the user that is no Elastic IP address |
| Secure | Every other network. Without the option the list is empty, and nothing is reported |
| Unknown | No value, or a text that is no network |
| Level | **warning**, `W-BROAD`: today danger |
| Write | The remediation too. A public address that AWS assigned automatically changes when the instance stops, and somebody else gets it. The address can also belong to an office, which is no fault: the user knows |
| Source | https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/elastic-ip-addresses-eip.html, https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/using-instance-addressing.html |

### `ec2-security-group-opens-port-to-all` (X-107)

| | |
|---|---|
| Item | A network, the path as above. The rule runs twice: argument 0 is `TCP` or `UDP` |
| Insecure | `cidr-is-all.json` is met, the direction is `ingress`, the protocol is argument 0, and the key of the ports is not one that another rule reports or that is meant for the public. For TCP these are `21`, `22`, `23`, `25`, `80`, `443`, `1433`, `1521`, `2049`, `3306`, `3389`, `5432`, `27017`; for UDP `53`, `80`, `443`; for both the whole ranges `0-65535` and `1-65535` |
| Secure | Everything else. A range such as `20-25` is not in the lists, so it is insecure |
| Level | warning, `W-BROAD` |
| Limit | The text says that ports for the web and those with a rule of their own are left out. The rule knows the port only, not what listens there |
| Source | https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html, https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/security-group-rules-reference.html |

### `elb-listener-allowing-cleartext` (X-105)

| | |
|---|---|
| Item | A listener of a Classic Load Balancer, `elb.regions.id.vpcs.id.elbs.id.listeners.id` |
| Fields | `Protocol`: `HTTP`, `HTTPS`, `TCP` or `SSL`. `LoadBalancerPort`: a number |
| Insecure | `HTTP` on every port, and `TCP` on every port but 443. A protocol that is none of the four counts as `TCP` |
| Secure | `HTTPS`, `SSL`, and `TCP` on port 443, because there the instances normally do the encryption |
| Unknown | `Protocol` has no value, or for `TCP` or another protocol the port has none |
| Level | danger, `D-LEAK` |
| Limit | With TCP the load balancer passes on what it gets. If the application encrypts by itself on another port, the finding is wrong, and on port 443 nobody checks that it does. The title has to be true for HTTP and TCP |
| Source | https://docs.aws.amazon.com/elasticloadbalancing/latest/classic/elb-listener-config.html |

### `route53-domain-transferlock-not-authorized` (X-104)

| | |
|---|---|
| Item | A registered domain, `route53.regions.id.domains.id` |
| Field | `name`, a text such as `example.de` |
| Insecure | The name ends with one of the top-level domains for which AWS says that a lock is not supported: `.ar` only as `.com.ar`, `.au`, `.ch`, `.cl`, `.de`, `.es`, `.eu`, `.fi`, `.it`, `.jp`, `.nl`, `.nz`, `.qa`, `.ru`, `.se`. `.au` and `.nz` include `.com.au`, `.net.au`, `.co.nz`, `.net.nz` and `.org.nz`. The dot counts: `.de` is not the end of `example.code` |
| Secure | Every other name, also `.fr` and `.co.za`, which have a lock now |
| Unknown | No value |
| Level | **review**, `R-INTENT`: today danger |
| Limit | Nobody can turn on a lock there, so this is no fault of the owner of the domain. The list is a copy of the pages of AWS, read on 2026-12-30, and can change |
| Source | https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/registrar-tld-list.html and the page of each top-level domain, https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/domain-lock.html |
