# P6-E: Step Functions, EventBridge, Kinesis, MSK and SageMaker

New AWS services in the default scan, each in its own commit. They share these properties:

- Every list is read to its last page. A failed or denied read is a collection gap of the service in that Region.
- A resource that was listed but not described stays in the report with `configuration_status` = `failed`, and the rules that need
  the missing values call it unknown.
- The new IAM actions are in the published policy, with access level List or Read. A role that uses the previous policy files gets
  collection gaps for these services until it is updated.
- The rules are on in `default` and `detailed`.
- Checked offline against the SDK models only, not against a live account.
- Rollback: revert the commit of the service. Older reports have no section for it and still open.

## Step Functions (`stepfunctions`)

Calls: `ListStateMachines`, `DescribeStateMachine`. Stored: name, ARN, type, status, description, role, log level and destinations,
X-Ray, encryption type and key. **Definitions are not requested** (`includedData=METADATA_ONLY`): they can hold literal secrets, and
an encrypted one would need `kms:Decrypt`.

| Rule | Level | Flagged when |
|---|---|---|
| `stepfunctions-state-machine-logging-disabled` | warning | The log level is OFF |
| `stepfunctions-state-machine-logs-execution-data` | review | The log includes the input and output of each step |

## EventBridge (`eventbridge`)

Calls: `ListEventBuses`, `ListRules` for each bus, `ListTargetsByRule` for each rule. Stored: bus name, ARN, policy and the
principals of other accounts; rule state, pattern, schedule and role; target ARN, role, dead-letter queue and retry limit. **Not
stored:** constant inputs, input templates, HTTP headers and query strings of targets, because they can hold secrets. Archives,
API destinations, schedules of EventBridge Scheduler and pipes are not collected.

| Rule | Level | Flagged when |
|---|---|---|
| `eventbridge-bus-open-to-everyone` | danger | The policy allows everyone and no condition names an organization, account or source |
| `eventbridge-bus-cross-account-access` | review | The policy names principals of other accounts |
| `eventbridge-rule-sends-to-another-account` | review | An enabled rule has a target in another account |

## Kinesis (`kinesis`)

Calls: `ListStreams`, `DescribeStreamSummary` and `GetResourcePolicy` for each stream. Stored: name, ARN, status, capacity mode,
shards, consumers, retention, encryption and key, policy and the principals of other accounts. Records are never read. Policies of
stream consumers, Data Firehose and Video Streams are not collected.

| Rule | Level | Flagged when |
|---|---|---|
| `kinesis-stream-not-encrypted` | warning | Server-side encryption is off |
| `kinesis-stream-open-to-everyone` | danger | The policy allows everyone and no condition names an organization, account or source |
| `kinesis-stream-cross-account-access` | review | The policy names principals of other accounts |

## MSK (`msk`)

Calls: `ListClustersV2`, `GetClusterPolicy` for each cluster (`NotFoundException` means that there is no policy). Stored: name, ARN,
type, state, version, brokers, subnets, security groups, public access, authentication methods, encryption, broker logs, policy,
tags. Kafka ACLs, SCRAM secrets, configurations and MSK Connect are not collected.

The first five rules apply to provisioned clusters. A serverless cluster is private, encrypted and asks for IAM by design.

| Rule | Level | Flagged when |
|---|---|---|
| `msk-cluster-publicly-accessible` | warning | Public access is on |
| `msk-cluster-unauthenticated-access` | warning | Unauthenticated access is on, or no authentication method is |
| `msk-cluster-plaintext-clients` | warning | Clients may connect without TLS |
| `msk-cluster-plaintext-between-brokers` | warning | Encryption within the cluster is off |
| `msk-cluster-without-broker-logs` | review | No log destination is on |
| `msk-cluster-policy-open-to-everyone` | danger | As for Kinesis |
| `msk-cluster-cross-account-access` | review | As for Kinesis |
