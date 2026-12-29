# Piarun Cloud Security

The language of a tool that reads the configuration of a cloud account, checks it against rules and writes a report for manual review. Its
central distinction is between "looked and found nothing" and "could not look".

## Language

### Scan and collection

**Scan**:
One run of the scanner against one account. It reads the account and never changes it.
_Avoid_: Audit, assessment run, launch

**Provider**:
A cloud platform that can be scanned, such as AWS, Azure or GCP. The provider adapter contract also accommodates Kubernetes as a non-cloud scan target.
_Avoid_: Vendor, platform

**Kubernetes Security Posture Management (KSPM)**:
Security assessment of a Kubernetes cluster through its Kubernetes API, whether self-managed or managed by a cloud provider. It is separate from the cloud provider's control-plane assessment.

**Account**:
The unit that one scan covers: an AWS account, an Azure subscription, a GCP project or a Kubernetes cluster.
_Avoid_: Tenant, client, environment

**Service**:
A group of resources that is collected, assessed and shown together. It usually matches a cloud service, but its name can differ from the
provider's.
_Avoid_: Module, product

**Resource**:
One object in the account that the scan collected, with its identifiers and observed configuration.
_Avoid_: Asset, entity

**Setting**:
A value that belongs to an account or Region itself and to no resource, such as a password policy.
_Avoid_: Property (that is a value of a resource), option, parameter

**Place**:
Where a resource or a collection gap is: provider, partition, account, service, and a Region or "global".
_Avoid_: Location, scope

**Collection**:
Reading resources from the provider's API. It is finished before any rule is evaluated.
_Avoid_: Fetching, crawling, discovery

**Collection gap**:
Something that a scan should have read and did not, with a reason: denied, unsupported, failed or partial. An empty answer from the provider
is not a gap.
_Avoid_: Error, missing data, empty result

**Inventory**:
The resources, settings and collection gaps that one collection brought. An empty inventory without gaps means that there is nothing; with gaps it
means that nobody knows.
_Avoid_: Assets, data

**Completeness**:
Whether a scan has no collection gaps and no rules that failed to evaluate.
_Avoid_: Coverage, success

**Coverage matrix**:
The list of services and Regions of a scan with how completely each was observed. It is not a compliance score.
_Avoid_: Coverage score

**Preflight**:
A check, before a scan, of which read permissions the credentials lack.
_Avoid_: Dry run, permission scan

### Rules

**Rule**:
A definition of one risky configuration: what to look at, which conditions flag it, why it matters and how to fix it.
_Avoid_: Check, control, test, policy

**Ruleset**:
The selection of rules for a scan, with the level and arguments of each.
_Avoid_: Policy, profile (unless it is a profile)

**Profile**:
A versioned ruleset that also states the organization's requirements or the benchmark it maps to.
_Avoid_: Standard, template

**Level**:
The severity that a ruleset gives a rule: danger, warning or review.
_Avoid_: Priority, risk score

**Review**:
The level of a rule whose result needs a decision by the organization. It claims neither a problem nor a pass.
_Avoid_: Info, low, note

**Control mapping**:
A link from a rule to a benchmark control that the rule gives evidence for. It does not prove compliance with the control.
_Avoid_: Compliance check, compliance result

**Catalog**:
Dated reference data that rules depend on, such as supported runtimes or certificate authorities, with its sources and review date.
_Avoid_: Database, list, lookup

### Findings and evidence

**Finding**:
The result of one rule in one report, over all resources that the rule checked. It can have no flagged items.
_Avoid_: Issue, vulnerability, alert

**Checked item**:
One resource, or part of a resource, that a rule evaluated.
_Avoid_: Test, scanned item

**Flagged item**:
One checked item whose observed configuration matches the rule.
_Avoid_: Finding (when one resource is meant), hit, failure

**Exception**:
A flagged item that the user has accepted. It is left out of the count, but it is not fixed.
_Avoid_: Suppression, ignore, false positive. For an error in the code, say "error"

**Outcome**:
What the evidence says about one checked item: secure, insecure, unknown or not applicable.
_Avoid_: Result, state

**Unknown**:
The outcome of an item whose evidence could not be read. It is never a pass.
_Avoid_: Pass, clean, skipped

**Finding status**:
What a finding says as a whole: flagged, incomplete, review, excepted, secure or not applicable. It is computed from the outcomes of its
items and the collection gaps of its data, and nobody can set it. "Excepted" means that every insecure item is an exception.
_Avoid_: State, result

**Item key**:
A name for a checked item that is an element of a list, made from its content, because its position can change.
_Avoid_: Index, hash

**Incomplete**:
The status of a finding or service with collection gaps or unknown items. Items that are already flagged stay valid.
_Avoid_: Failed, error

**Not applicable**:
The status of a rule that has nothing to check in the account, although collection was complete.
_Avoid_: Unknown, passed

**Evidence**:
The observed values that support an outcome, together with where they came from.
_Avoid_: Proof, details

**Evidence card**:
The evidence for one insecure or unknown resource of a finding, with what was confirmed and what was not verified.
_Avoid_: Detail panel, confidence card

**Confidence**:
How strongly the evidence supports a finding. It follows from fixed rules and is not a probability.
_Avoid_: Risk score, likelihood, severity

**Attack path**:
A chain of observed permissions and relationships through which an identity could reach a more powerful role or data. It is a candidate for
review, not a proven exploit.
_Avoid_: Exploit, kill chain, vulnerability

### Reports

**Results**:
The saved data of one scan: resources, findings and collection status.
_Avoid_: Output, dump

**Report**:
The results together with the offline pages that show them. It is confidential.
_Avoid_: Dashboard (that is the report's first page), export

**Export**:
Findings of a saved report converted to another format for another system.
_Avoid_: Report, snapshot

**Comparison**:
The classification of every flagged item in two reports of the same account.
_Avoid_: Diff, history

**Resolved**:
A flagged item that the later report looked at again and no longer flags. If the later report did not look, the item is no longer assessable.
_Avoid_: Fixed, gone, closed

**Evidence snapshot**:
A signed file with finding observations of a report, in which identifiers are replaced by keyed tokens.
_Avoid_: Backup, export, anonymized report

**Replay**:
Checking a snapshot again offline, without access to the account.
_Avoid_: Rescan, rerun
