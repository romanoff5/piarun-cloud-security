# Notes for ticket 34

Written by the writer of the rules, one part for each batch. Its links and names of folders belong to its own folder.

## Batch 1: EC2 and CloudFront

Eleven files with the fields that `given/34/` does not have. Nothing in `given/` was changed.

### Changes after the first version

- **Repaired `remediation` from `given/34/`,** as asked after the batch was accepted. Everything else in these three files is as before.
  - `ec2-ebs-snapshot-not-encrypted` and `ec2-ebs-volume-not-encrypted`: "new volumes and snapshots" is now "new volumes and snapshot copies".
  - `cloudfront-distribution-insufficient-viewer-security`: the last sentence begins with "On a standard distribution,".
- **Files after 23:46.** All eleven were written again at 23:50, before my report. I did not note the time of each edit. The last rewording, for phrases that were too close to AWS, touched the rationale of `ec2-ebs-snapshot-not-encrypted` and the remediations of `ec2-ebs-default-encryption-disabled` and `ec2-instance-type`. Shortly before, one word changed in the rationale of `ec2-ebs-snapshot-public`, and one half sentence in that of `ec2-instance-with-public-ip`.
- **Answers to the questions below.** 1: the limit in the rationale is enough. 2: the level stays. 3: nothing changes.

### Open questions

1. **`cloudfront-distribution-insufficient-viewer-security`, multi-tenant distributions.** The requirement says that nobody can choose the minimum version with this certificate. AWS says this for standard distributions only. A multi-tenant distribution can have any policy together with the default certificate, and gets `TLSv1.2_2021` if nobody chooses one. The given condition reports it all the same. Does the scanner collect such distributions? If so, the condition or the list of items needs a decision. The rationale names the limit, and the title stays true.
2. **`ec2-ebs-snapshot-public`, "Block all sharing".** The requirement says that every account can create a volume. In a Region with block public access in the mode **Block all sharing**, AWS treats public snapshots as private, but their attributes still say "public". The rule reports them as "danger" although nobody outside has access at that moment. The permission counts again when the mode changes. The title therefore speaks of the permission, and the rationale names the case. Should such a snapshot keep its level?
3. **`cloudfront-distribution-cleartext-origin`, `match-viewer`.** If every cache behavior requires HTTPS or redirects to it, requests to such an origin use HTTPS too. AWS itself describes this combination as the right one for `match-viewer`. The rule reports it, because it does not read the viewer protocol policy. The title says "permits HTTP", which is true for both values.

None of these holds up a file.

### Given texts that a source contradicts

These are repaired now, see above.

| File, field | Given | What AWS says |
|---|---|---|
| `cloudfront-distribution-insufficient-viewer-security`, remediation | The default certificate "always permits TLS 1.0" | True for standard distributions only, see question 1 |
| `ec2-ebs-snapshot-not-encrypted` and `ec2-ebs-volume-not-encrypted`, remediation | With encryption by default, "new volumes and snapshots are encrypted" | The setting is for new volumes and for copies of snapshots. A new snapshot of an existing unencrypted volume stays unencrypted |

These are not wrong, but incomplete or outside of the subject:

- `ec2-ebs-volume-not-encrypted`, remediation: the copy of the snapshot is not needed. An encrypted volume can be created from the unencrypted snapshot directly.
- `cloudfront-distribution-insecure-origin`, remediation: "TLSv1.2 as the minimum for custom origins" is about the origin, and the rule is about viewers.
- `cloudfront-distribution-cleartext-origin`, remediation: CloudFront does not accept a certificate that the owner signed. It has to come from a trusted authority, or viewers get the error 502. Some AWS origins need no certificate of their own.
- `cloudfront-distribution-insufficient-viewer-security`, remediation: the new domain name also needs a DNS record. URLs with the `cloudfront.net` name have to be replaced in links.
- `ec2-instance-with-user-data-secrets`, remediation: user data can be changed only while the instance is stopped. Data on instance store volumes is lost by the stop.

### What I found

- **Public AMI.** Turning on block public access does not close an image that is public already. The given remediation has the right order. Block public access for snapshots does not cover the snapshots of a public AMI. An image with encrypted volumes cannot be public.
- **Sharing an encrypted snapshot.** It can be shared with single accounts only, and the other account needs the right to use a customer managed key. Since this can now be an *associated* key, a snapshot under the AWS managed key can be shared as well, but with more work. The remediation of `ec2-ebs-default-encryption-disabled` says "harder" and not "impossible" for this reason.
- **Default encryption.** Nobody can make an exception for a single volume in a Region where it is on.
- **Change of the instance type.** Only the page about stopping an instance says that data on instance store volumes is lost, so it is in `references`. The console offers compatible types only. Drivers, processor architecture and the number of volumes decide which these are; the text leaves out the list to stay short.
- **Public IPv4 address.** After an Elastic IP address is taken away, AWS can assign a new public address, so the remediation asks for a check. The setting **Auto-assign public IP** has an effect on the primary network interface only.
- **Security policies.** All four reported policies also offer TLS 1.2 and 1.3. TLS 1.1 is in all four, TLS 1.0 in three, SSL 3.0 in one. The title is true for each.
- **"A current browser chooses TLS 1.2 or 1.3"** comes from the requirement. The pages of AWS show only that both versions are offered.
- **The same distribution twice.** With the default certificate, AWS sets `TLSv1` for a standard distribution, so both rules about viewers report it if the scan has this value.

### Conditions

- Four conditions are given. Each of the seven new ones has exactly one question and starts at the item.
- `ec2-instance-with-public-ip` uses `notNull`, which always gives an answer. An empty text would count as a value. AWS does not describe such an answer.
- `ec2-instance-type` compares exactly, with upper and lower case. If the argument is missing, no instance is reported.
- `ec2-instance-type`: the title and the rationale contain the argument. I assume that `_ARG_0_` is replaced in the rationale as in the title; RULE-FORMAT.md says "everywhere in a rule file".

### Checks

- Own evaluator, 93 cases over all eleven conditions, also the given ones: every row of the tables, absent and `null` entries, absent and `null` parents such as `Association` and `viewer_certificate`, every combination of the three origin policies, all nine security policies, and two arguments. No difference from the tables. **Nothing ran in the engine of the product.**
- No title of this batch is used by another rule in `out/`. Titles that appear twice elsewhere in `out/` belong to versions of the same rule in several folders. The longest has 66 characters.
- No six words in a row match the 1068 AWS pages that I compared, the requirements or the guides. Two short phrases remain: the place in the console, shared with the sample `ec2-security-group-opens-known-port-to-all`, and "TLS 1.0 or 1.1", shared with two given files of batch 2.
- Every address in `references` answers with the right page. No rule has more than two beyond those that the requirement names.

### Pages read

At `docs.aws.amazon.com`, on 2026-12-30: all pages in `references`, and `sharing-amis`, `AMIEncryption`, `how-ebs-encryption-works`, `share-kms-key`, `resize-limitations`, `working-with-ip-addresses`, `user-data`, `using-https-viewers-to-cloudfront`, `API_ViewerCertificate`, `API_InstanceNetworkInterface`, `API_InstanceNetworkInterfaceAssociation`, `API_CreateSnapshot` and `API_Image`.

## Batch 2: load balancers and Route 53

Eight files. `elbv2-older-ssl-policy` has no file, because all its fields are given and no text needed a repair. `elb-listener-allowing-cleartext` and `route53-domain-transferlock-not-authorized` are not in `given/34/` and were not written.

### Open questions

1. **`elbv2-older-ssl-policy` misses three policies.** The given condition lists eight policies. The AWS tables show three more that permit TLS 1.0 or 1.1: `ELBSecurityPolicy-FS-1-1-2019-08` and `ELBSecurityPolicy-FS-2018-06` for both kinds of load balancer, and `ELBSecurityPolicy-2015-05` for Network Load Balancers. By the condition alone, a listener with one of them is **secure**, unless another check of the product makes it unknown. I changed nothing, because the condition is given. Should they be added?
2. **`elbv2-older-ssl-policy`, title.** It says "ALB Listener", but the path takes the listeners of every kind of load balancer, and a TLS listener of a Network Load Balancer has a policy too. If such listeners are evaluated, the title is wrong for them. Their access logs also call the field `tls_protocol_version` and not `ssl_protocol`, as the remediation says. AWS does not decide this, the scanner does, so I did not repair it.
3. **`elbv2-no-access-logs` and CloudWatch Logs.** Both kinds of load balancer have a newer way of logging through CloudWatch Logs, which can also deliver to Amazon S3. The attribute stays `false` then, and the rule reports the load balancer all the same. The title therefore says only that access logs to S3 are "turned off", and the rationale names the limit.

None of these holds up a file.

### Given texts

No repair was needed. Incomplete: `elbv2-listener-allowing-cleartext`, remediation, offers "an HTTPS or TLS listener". The rule reports HTTP listeners only, and these belong to Application Load Balancers, which have HTTPS and no TLS listeners.

### What I found

- **"Dynamic paths".** The requirement refers to this section of the rule format. My copy of RULE-FORMAT.md does not have it. I used the path of `listener_protocols` exactly as the requirement writes it.
- **`elbv2-http-request-smuggling`.** AWS says that `routing.http.desync_mitigation_mode` was added later as the wider protection, that its default is `defensive`, and that not both attributes are needed. The rationale names it. This supports the level "warning".
- **`route53-domain-no-transferlock`.** The authorization code is not needed for every domain: AWS names `.co.za` as an exception. The text says "for most domains".
- **`route53-domain-no-autorenew`.** The holder can often still renew or restore a domain after its date, and AWS sends mails before. The text therefore says "later". Some registries delete a domain even before its date.
- **`elbv2-no-deletion-protection`.** It is for Gateway Load Balancers too. AWS does not say on these pages that a new load balancer gets another DNS name; this comes from the requirement.
- **`elb-older-ssl-policy`.** The table of AWS shows TLS 1.0 and 1.1 for the newest policies and none with SSL 3.0. The page that explains policies has moved to `elb-ssl-security-policy`; the reference has the new address.

### Conditions

- `elbv2-listener-allowing-cleartext`: see "Corrections".
- `elbv2-no-access-logs`: the kind of the load balancer is asked twice, for two different values, as in the table. If it has no value, the outcome is unknown also with a TLS listener.

### Corrections

After batches 1 and 2 ran in the engine of the product, `conditions` changed in four files, and nothing else in them.

- **`elbv2-http-request-smuggling`, `elbv2-no-access-logs`, `elbv2-no-deletion-protection`.** `Value` is now compared with the text `false`, with `equal`. Every other text is secure, also `False` and an empty one, and no value is unknown. A Boolean `false` would be secure too, because its text is `False`; AWS sends texts.
- **`elbv2-listener-allowing-cleartext`.** The condition now asks for both facts: `'Type': 'redirect'` and `'Protocol': 'HTTPS'`. I added a third question: the text must not contain `'Type': 'fixed-response'`. Without it, a fixed response whose message contains both texts would be secure. The order of the fields does not matter.
  - Later the requirement changed: for HTTP, `DefaultActions` without a value counts as no redirect. The three questions now stand in an `or`, and two of them use `notContainString`, which is met without a value. Such an HTTP listener is insecure.
  - Without `Protocol`, the outcome is unknown, with one exception: if the default action goes to HTTPS, it is secure, because the listener would be secure with every protocol.
- **Checks.** 139 new outcomes: nine other values of `Value` for each kind of load balancer, and fixed responses whose message contains one or both texts. All 2747 outcomes of batches 2 to 4 agree with the tables in my own evaluator. The corrections ran in the engine of the product, except for the later change of the listener rule.
- **`elbv2-older-ssl-policy`** has a file since batch 5, see `NOTES-5.md`.

## Batch 3: security groups

Twelve files. `ec2-instance-types`, `ec2-security-group-whitelists-non-elastic-ips` and `ec2-security-group-opens-port-to-all` are not in `given/34/` and were not written.

### Open questions

1. **The three rules about known networks also look at outbound rules.** The requirement names no direction, so an outbound entry for a range of AWS is reported as well. AWS itself describes this use: allow outbound traffic only to its published ranges. My conditions follow the table. The titles say "Rule With a Network", and the rationale of `ec2-security-group-whitelists-aws` speaks of both directions. Should outbound entries be reported?
2. **`ec2-security-group-whitelists-unknown-cidrs`, special ranges.** "Private" means the three IPv4 ranges. Private IPv6 addresses (`fd00::/8`), `100.64.0.0/10` and halves of the internet such as `0.0.0.0/1` are therefore reported here. The title is true for them. The halves can be reported twice, here and by the rules about all addresses.
3. **`1-65535` for protocols without ports.** The requirement says that the key is `1-65535` if AWS names no ports. An inbound rule for such a protocol, for example number 50, then counts as "all ports", and three rules report it. Is that intended?

None of these holds up a file.

### Given texts

No source contradicts one. Incomplete: the remediation of `ec2-security-group-opens-icmp-to-all` asks for a rule for path MTU discovery. AWS says that a security group lets these answers in without such a rule if the connection is tracked.

### What I found

- **The page `AWSEC2/latest/UserGuide/security-group-rules.html` has moved.** It leads to `vpc/latest/userguide/security-group-rules.html`, which is in `references` instead.
- **Published ranges.** AWS does not publish the ranges of all services, and ranges that customers bring to AWS are not in the list. That other customers get addresses from it comes from the requirement; AWS says that services built on Amazon EC2 share its address space.
- **Default group.** AWS adds the outbound rule for IPv6 only if the VPC has an IPv6 range.
- **What sets each title apart.** "From Any Address", "Between Its Own Members", "an Inbound Rule for All Ports", "a Range of Ports", "the Plain Text Port of ...", "ICMP or ICMPv6"; for the groups "in Use With Its Initial Rules", "Still Has Its Initial Rules" and "Without a Known Use"; for the networks "From the AWS IP Address Ranges", "Not in Your List" and "Outside All Known Ranges".

### Conditions

- `ec2-default-security-group-with-rules`: see "Corrections".
- `ec2-security-group-opens-port-range`: see "Corrections".
- `ec2-security-group-whitelists-unknown-*`: with an empty list, `notInSubnets` has to be met for every network. The rule format does not say this in words. My evaluator does it that way; please confirm it in the engine.
- `ec2-security-group-opens-plaintext-port`, given: it does not report the protocol `ALL` or all TCP ports. Other rules do.

### Corrections

After the run in the engine of the product, only `conditions` changed in two files.

- **`ec2-default-security-group-with-rules`.** `protocols` is asked with `notEmpty` instead of `lengthMoreThan`. No value now counts as not empty, and so does every other value that is not an empty list or object, for example a text or a number.
- **`ec2-security-group-opens-port-range`.** The pattern is `[0-9]+-[0-9]+` without `$`. The key only has to begin with a range; what follows does not matter. `0-65535` and `1-65535` are still left out if they are the whole key.

All 2743 outcomes of batches 2 to 4 and the 3118 of batch 5 agree with the updated tables in my own evaluator. The corrected conditions have not run in the engine of the product.

## Batch 4: VPC

Six files. `vpc-routing-tables-with-peering` has no file, because all its fields are given and no text needed a repair.

### Open question

**A deny rule with a lower number.** AWS applies the first rule that matches, starting with the lowest number. An ACL can have a deny rule 90 and an allow-all rule 100, and then it does stop something. The field `allow_all__ARG_0__traffic` names the number of the allow-all rule. I do not know whether the scanner looks at deny rules before it. The titles and texts say only that there is a rule for all traffic, and the two rationales about such rules name the limit. If the scanner already takes care of this, the limit can go.

It does not hold up a file.

### Given texts

No source contradicts one. Incomplete: the rationale of `vpc-routing-tables-with-peering` says that resources reach the whole peer network "as far as security groups and network ACLs allow". The peer VPC also needs a route back, as the page of AWS says. The page that the requirement names, `vpc-peering-routing`, is not in the given `references`; there is another page of the same guide.

### What I found

- **IPv4 and IPv6 are separate.** A rule for all IPv4 traffic does nothing for IPv6. The field is not `0` if one of the two is open, and the texts say "IPv4 or IPv6".
- **What an ACL does not filter.** Traffic within the subnet, DNS requests to the resolver of the VPC and the instance metadata service. The texts leave this out to stay short.
- **An ACL without a subnet.** Every subnet always has an ACL, so nothing is left without one if an unused ACL is deleted.
- **Flow logs.** They cannot be edited, only replaced. They can also be made for a single network interface. The rule looks at the subnet and its VPC only, and the rationale says so.

### Conditions

- `vpc-network-acl-not-used`: see "Corrections".
- `vpc-subnet-with-bad-acls`, given: if the ACL of the subnet is not in the results, the condition alone says insecure, because `notEqual` is met without a value. The requirement says that another check makes this unknown.
- With the two arguments, all four titles have at most 79 characters.

### Checks for batches 2, 3 and 4

- **Conditions.** Own evaluator, written from RULE-FORMAT.md, with whole results and the real paths, macros and shared files from `out/108/conditions/`. 2368 outcomes for 28 rules, also the two without a file, no difference from the tables. They cover every row, absent and `null` values and parents, both directions, both pairs of arguments, and an empty and a filled list of the user. The ranges of AWS were three examples and not the file of the product. **Nothing ran in the engine of the product.**
- **Titles.** All 39 are different, and none is used elsewhere in `out/`.
- **Equal words.** No six words in a row match 1117 pages of AWS or the requirements. Two short phrases are shared with the sample `ec2-security-group-opens-known-port-to-all`. Between the texts of this ticket, parts of titles and names of places in the console repeat.
- **References.** Every address answers with the right page. No rule has more than two beyond those that the requirement names.

### Pages read for batches 2, 3 and 4

At `docs.aws.amazon.com`, on 2026-12-30: all pages in `references`, and `describe-ssl-policies` for both kinds of load balancer, `network-load-balancers`, `API_LoadBalancerAttribute`, `API_RedirectActionConfig`, `domain-restore-expired`, `path_mtu_discovery`, `vpc-peering-routing` and `peering-configurations-partial-access`.

### Corrections

After the run in the engine of the product, only `conditions` changed in one file.

- **`vpc-network-acl-not-used`.** The requirement changed: an absent `Associations` is now unknown, like `null`. The question about an absent entry is gone, and only `empty` is left. By the rule format, `empty` is also met by a list that holds only `null`.

All 2743 outcomes of batches 2 to 4 and the 3118 of batch 5 agree with the updated tables in my own evaluator. The corrected conditions have not run in the engine of the product.

## Batch 5: five rules with repaired answers

Six files: the five rules, and `elbv2-older-ssl-policy` with a repaired `description` and `remediation`. `NOTES-2.md` still says that this last rule has no file; that is out of date now. No other file in `out/34/` was changed.

### Open questions

1. **`route53-domain-transferlock-not-authorized`, capital letters and a dot at the end.** `EXAMPLE.DE` and `example.de.` come out secure, because the pattern has small letters only and ends after the last label. I expect that Route 53 returns names in small letters without that dot, but I have not confirmed it in a source. Does the scanner change names before the rule sees them?
2. **`ec2-security-group-whitelists-non-elastic-ips`, a range without `is_elastic`.** The requirement says that each range has the field. If one lacks it, my evaluator leaves the range out, so nothing is reported for it. The rule format describes the macro only with an empty filter, so please check this in the engine, together with the filter itself.

Neither holds up a file.

### Repaired given texts

- **`elb-listener-allowing-cleartext`, `remediation`.** "HTTPS or TLS listener" is now "HTTPS or SSL listener": a Classic Load Balancer calls the protocol SSL and has none with the name TLS. "a TLS 1.2 or later security policy" is now "a TLS 1.2 security policy": the table of AWS shows no policy with TLS 1.3 for this kind.
- **`elbv2-older-ssl-policy`, as asked.** "ALB Listener" is now "Load Balancer Listener", and the field `tls_protocol_version` stands beside `ssl_protocol` for a Network Load Balancer.

The other given texts of this batch agree with the sources.

### What I found

- **Top-level domains.** The page of AWS links to 393 pages with a section about the lock: 373 say "Supported", 20 "Not supported". The 20 are exactly those of the requirement, with `.com.au`, `.net.au`, `.co.nz`, `.net.nz` and `.org.nz`. The pattern gives the right answer for all 393.
- **`.com.ar` and `.ru`.** Domains under `.com.ar` have no authorization code, so for them only the contact data and the mail matter. AWS no longer renews `.ru` domains and asks their holders to move them to another registrar at once. The texts do not mention either point.
- **TCP on port 443.** AWS describes TCP listeners with the encryption on the instances, and names port 443 for it. This supports the exception in the table.
- **Public addresses.** An address that AWS assigned automatically goes back to a pool when the instance stops, and cannot be asked for again.

### Conditions

- `ec2-instance-types`: argument 1 stands alone as the expected value, so that a list stays a list. A single text as argument 1 also works in my evaluator, which treats it as a list of one; the rule format does not say so. An empty list reports nothing.
- `ec2-security-group-opens-port-to-all`: the ports of TCP and UDP are in two branches. UDP on port 22 and TCP on port 53 are therefore reported, as the table says.
- `elb-listener-allowing-cleartext`: see "Corrections".
- `route53-domain-transferlock-not-authorized`: `match` starts at the beginning of the text, so the pattern starts with `.+` and a dot.

### Checks

- **Conditions.** Own evaluator, 3086 outcomes for the five rules, no difference from the tables. They cover every port that the table names, with TCP, UDP, `ALL` and ICMP, in both directions, and others such as `8080`, `20-25` and `1-65534`; the 20 top-level domains and 31 others, with names such as `example.code` and `examplede`; absent and `null` values; argument 1 as a list of three, a list of one, an empty list and a text; and the ranges of the user with and without entries. The 2368 outcomes of batches 2 to 4 were run again without a difference. **Nothing ran in the engine of the product.**
- **Titles.** All 44 are different, none is used elsewhere in `out/`, and the longest has 77 characters.
- **Equal words.** No six words in a row match 1524 pages of AWS, the requirements or the other texts, apart from the repaired given fields.
- **References.** Every address answers with the right page.

### Pages read

At `docs.aws.amazon.com`, on 2026-12-30 and 2026-12-31: all pages in `references`, the pages of all top-level domains in the list, `using-elb-listenerconfig-quickref`, and `API_Listener` for both kinds of load balancer.

### Corrections

After the run in the engine of the product, only `conditions` changed in one file.

- **`elb-listener-allowing-cleartext`.** The requirement now says that a protocol that is none of the four counts as `TCP`. The second branch therefore asks for every protocol that is not `HTTPS` or `SSL`. This is `not` around `containAtLeastOneOf`, because `containNoneOf` would be met without a value. The port is still asked with `not` around `equal`, so a missing port stays unknown.

All 2743 outcomes of batches 2 to 4 and the 3118 of batch 5 agree with the updated tables in my own evaluator. The corrected conditions have not run in the engine of the product.
