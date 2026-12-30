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
