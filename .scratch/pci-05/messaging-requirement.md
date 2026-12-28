# Messaging, compute and certificates: what is left to write

Requirement for [ticket 29](../pci-01r/issues/29-aws-collectors-messaging-compute.md), written on 2026-12-28. Its author has read the inherited files; whoever writes the code has not.
The [requirement of the base](base-requirement.md) names files that stay closed, and its rules hold here too. The [conditions for every ticket](../pci-01r/spec.md#conditions-for-every-ticket) hold as well.

**Closed, with their Git history:** everything in `ScoutSuite/`, the same files of upstream, and `.claude/`, which can hold older copies. Searches leave these folders out.

Own code of the owner is already in the files named here and is **not written again**: use it and leave it. Only the parts called "missing" are missing.

## For all services

The sections "For all services" of the [network](network-requirement.md#for-all-services), the [storage](storage-requirement.md#for-all-services) and the [logging requirement](logging-requirement.md#for-all-services) hold here too.
Look at `facade/codebuild.py`, `facade/redshift.py`, `facade/details.py`, `resources/codebuild/`, `resources/redshift/` and `resources/listed.py` for the style. `list_or_gap` of `facade/ec2_lists.py` is "the usual gap".

- Every service class is a `Regions` for the service that the table names, with the children in this order. Every `resources/SERVICE/__init__.py` exists and is empty.
- **"A refused detail"** (X-45): the gap `record_listing_failure(service, error, OPERATION, region)`, a message, and the entry stays with what the text says. An answer without the field that is asked for counts as such a failure.
- "Necessary" means: read in a way that raises if it is missing. That is how it is today; what follows from it is a question for the owner.
- Methods named in quotation marks are used by tests under these names, some on an object that has only the attributes that the text names.

Requests: not more than named here. Blocking requests go through `run_concurrently`.

## 1. SNS

`tests/contract/test_aws_sns.py` says what it does. All files are missing: `facade/sns.py` with `SNSFacade`; `resources/sns/base.py` with `SNS` for `sns` with the child `topics` (`Topics`), `topics.py`, `subscriptions.py`.

- `get_topics(region)`: `ListTopics`, key `Topics`, with the usual gap. A detail is `attributes`: the `Attributes` of `GetTopicAttributes` for the `TopicArn`. If it is refused, the field is missing; in place of the message a warning if the error has `NotFound` in its text, because the topic was deleted meanwhile. The gap stays also then.
- `get_subscriptions(region, topic_name)`: those of `ListSubscriptions`, key `Subscriptions`, whose topic has this name, in the order of AWS; the list once for each Region. Each has all fields, with `topic_name` in place of `TopicArn`, which is necessary: the part after the last colon.
  An error of the list leaves the method. The list is remembered as soon as it was read: a subscription without `TopicArn` lets the method raise for every topic of the Region, but AWS is not asked again.
- **`Topics(facade, region)`** is composite with the child `subscriptions` (`Subscriptions`). "_parse_topic(raw)", ID `get_non_provider_id(name)`: all fields without `attributes`, with `arn` in place of `TopicArn`, and `name`, the part of the ARN after the last colon. From the `attributes`, which can be missing:
  `Owner` and `DisplayName`; `Policy`, `DeliveryPolicy` and `EffectiveDeliveryPolicy`, each read as JSON and with `normalize_policy_statements`; all five `None` if missing. `KmsMasterKeyId` only if it is there.
- **`Subscriptions(facade, region, topic_name)`** has the key `protocol`: `{Protocol: list of its subscriptions}`. A subscription has all fields without `Protocol`, with `arn` in place of `SubscriptionArn`; both are necessary. The base would count the keys; `subscriptions_count` of a topic is the number of its subscriptions that are in the report.
  If their list fails, the object stays empty, without `protocol`. If one of them lacks a necessary field, those before it stay. Both leave one gap, the one that the base makes for `subscriptions`.

## 2. SQS

`tests/contract/test_aws_sqs.py` says what it does.

| File in `piarun/providers/aws/` | There | Missing |
|---|---|---|
| `facade/sqs.py` | Everything: `SQSFacade` with `get_queues(region, attribute_names)`: pairs of the URL and the attributes, or `None` in place of them if AWS refused them | Nothing |
| `resources/sqs/unread_queue.py` | Everything: `known_from_the_url(partition, region, queue_url)`: ID and queue without attributes | Nothing |
| `resources/sqs/base.py`, `queues.py` | – | `SQS` for `sqs` with the child `queues` (`Queues`) |

- **`Queues(facade, region)`** asks for the attributes `CreatedTimestamp`, `Policy`, `QueueArn`, `KmsMasterKeyId` and `SqsManagedSseEnabled`. "_parse_queue(queue_url, attributes)", ID `get_non_provider_id(name)`: `arn` (`QueueArn`, necessary), `name`, the part of the ARN after the last colon, `QueueUrl`,
  `kms_master_key_id`, `sqs_managed_sse_enabled` and `CreatedTimestamp` from the attributes, `None` if missing; `Policy`: read as JSON and with `normalize_policy_statements`, `{'Statement': []}` if missing. The method does not change the attributes. Without attributes the queue comes from `known_from_the_url`.

## 3. SES

`tests/contract/test_aws_ses.py` says what it does. All files are missing: `facade/ses.py` with `SESFacade`; `resources/ses/base.py` with `SES` for `ses` with the child `identities` (`Identities`), `identities.py`, `identity_policies.py`.

- `get_identities(region)`: the names from `ListIdentities`, key `Identities`, with the usual gap; then for each a pair of the name and its DKIM attributes, side by side, in the order of the names: `DkimAttributes[name]` of `GetIdentityDkimAttributes` for `Identities=[name]`. A refused detail is `None` in place of the attributes.
- `get_identity_policies(region, identity_name)`: `{name: text of the policy}`, the `Policies` of `GetIdentityPolicies` for the `PolicyNames` of `ListIdentityPolicies`, one request each, without pages. Without names `{}` and no second request.
  If the names are refused: gap and message, and `{}`. If the content is refused: gap and message, and the error leaves the method. Both gaps have the operation `IdentityPolicies`.
- **`Identities(facade, region)`** is composite with the child `policies` (`IdentityPolicies`). "_parse_identity(raw)", with such a pair, ID `get_non_provider_id(name)`: `name`, `DkimEnabled`, `DkimVerificationStatus`, both necessary in the attributes. Without attributes both are `None` and `details_collection_status` is `failed`; only then this field is there.
  ARN: `ses`, the owner of the facade, `identity`, with the name.
- **`IdentityPolicies(facade, region, identity_name)`**, ID is the name of the policy: the policy, read as JSON and with `normalize_policy_statements`, and in it `arn`: `ses`, an **empty** account, `identity-policy`, with the name of the policy.

## 4. Lambda

`tests/contract/test_aws_lambda.py` says what it does. The service is `lambda` in requests, gaps of the facade and `Regions`; the attribute of the facade and the folder are `awslambda`.

| File in `piarun/providers/aws/` | There | Missing |
|---|---|---|
| `resources/awslambda/function_evidence.py` | Everything: `runtime_lifecycle_status(function)` for a dictionary with `runtime` and `package_type`; `add_environment(function, environment, detector)`, which adds the fields of the variables to the dictionary | Nothing |
| `facade/awslambda.py` | – | `LambdaFacade` |
| `resources/awslambda/base.py`, `functions.py` | – | `Lambdas` for `lambda` with the child `functions` (`Functions`) |

- `get_functions(region)`: `ListFunctions`, key `Functions`. If it raises: the gap `ListFunctions` **without** a Region, a message, `[]`.
- `get_access_policy(function_name, region)`: the `Policy` of `GetPolicy` of `lambda`, read as JSON; `None` if the answer has none. After any failure, also of reading the JSON: a message only, and `None`. No message if the error has `ResourceNotFoundException` in its text: then there is no policy.
- `get_role_with_managed_policies(role_name)`: from `iam`, without a Region: the `Role` of `GetRole`, and in it `policies`: every page of `ListAttachedRolePolicies`, key `AttachedPolicies`, whole or not at all. Each policy gets `Document`: that of the `PolicyVersion` of `GetPolicyVersion` for the `DefaultVersionId` of the `Policy` of `GetPolicy`. The policies are read one after the other, in the order of AWS, up to the first failure.
  If an answer lacks the version or the document, the field is missing. After any failure: `None` and a message only, or a warning if the error has `NoSuchEntity` in its text.
- **`Functions(facade, region)`**, "_parse_function(raw)", async, ID `get_non_provider_id(name)`. Only these fields, `None` if missing: `name` (`FunctionName`), `arn` (`FunctionArn`), `runtime`, `package_type`, `handler`, `code_size`, `description`, `timeout`, `memory_size`, `last_modified`, `code_sha256` (`CodeSha256`), `version`, `tracing_config`, `revision_id`
  from the AWS fields of the same names in capitals, and:
  - `runtime_lifecycle_status`; `role_arn` (`Role`, necessary);
  - `execution_role`: what `get_role_with_managed_policies` returns for the part of the ARN of the role after the last slash. If it is there, it has `policy_statements`: the statements of every `Document` with a `Statement`, one after the other, after `normalize_policy_statements`;
  - `access_policy`: what `get_access_policy` returns. In place of nothing: `{'Version': '2012-10-17', 'Id': 'default', 'Statement': []}`. That a refused policy looks the same is as today and an open question; one comment in the code says so;
  - the fields of `add_environment` for `Environment`, with `facade.secret_detector`.

## 5. EMR

`tests/contract/test_aws_emr.py` says what it does. All files are missing: `facade/emr.py` with `EMRFacade`; `resources/emr/base.py` with `EMR` for `emr` with the child `vpcs` (`EMRVpcs`), `vpcs.py`, `clusters.py`.

- `get_clusters(region)`: `ListClusters`, key `Clusters`. If it raises: the gap `ListClusters` **without** a Region, a message, `[]`. Then for each entry "_get_cluster(listed, region)", side by side, in the order of the list: the `Cluster` of `DescribeCluster` for the `Id`. A refused detail is the entry of the list with `details_collection_status`: `failed`.
- **`EMRVpcs(facade, region)`**: AWS does not name the VPC of a cluster. All clusters are in one entry `EMR-UNKNOWN-VPC`, a dictionary with the child `clusters` (`EMRClusters`), also if there are none. A later step of the scan finds their VPC. This is not a `Vpcs` of `resources/vpcs.py`, and EC2 is not asked.
- **`EMRClusters(facade, region)`**, "_parse_cluster(raw)", ID `Id`: all fields, with `id`, `name` and `arn` in place of `Id`, `Name` and `ClusterArn`, all three necessary.
- After `EMR.fetch_all` with the parameters of `Regions`, each Region and the service have `clusters_count`; `count_over_vpcs` of `resources/vpc_counts.py` does that.

## 6. ACM

`tests/contract/test_aws_acm.py` says what it does.

| File in `piarun/providers/aws/` | There | Missing |
|---|---|---|
| `facade/acm_summary.py` | Everything: `EVERY_CERTIFICATE`, the parameters of the list; `known_from_the_list(summary)`: a certificate without its description | Nothing |
| `resources/acm/certificate_fields.py` | Everything: `CertificateFields`, a `ListedInRegion` with "_parse_certificate(raw)" | Nothing |
| `facade/acm.py` | – | `AcmFacade` |
| `resources/acm/base.py`, `certificates.py` | – | `Certificates` for `acm` with the child `certificates`, a class that is called `Certificates` too, on top of `CertificateFields` |

- `get_certificates(region)`: `ListCertificates`, key `CertificateSummaryList`, with these parameters and the usual gap; then for each entry "_get_certificate(summary, region)", side by side, in the order of the list: the `Certificate` of `DescribeCertificate` for the `CertificateArn`. A refused detail is what `known_from_the_list` makes.

## 7. Secrets Manager

`tests/contract/test_aws_secretsmanager.py` and `tests/test_rc9_secretsmanager.py` say what it does. No request may ask for a value.

| File in `piarun/providers/aws/` | There | Missing |
|---|---|---|
| `facade/secretsmanager.py` | Everything: `SecretsManagerFacade` with `get_secrets(region)` | Nothing |
| `resources/secretsmanager/secret_status.py` | Everything: `add_statuses(secret, raw, as_of)`, which adds what follows from the fields | Nothing |
| `resources/secretsmanager/base.py`, `secret_metadata.py` | – | `SecretsManager` for `secretsmanager` with the child `secrets`, the class `Secrets` |

- **`Secrets(facade, region)`**, "_parse_secret(raw, as_of=None)", ID `get_non_provider_id(ARN)`: `id`, `arn` (`ARN`), `kms` (`KmsKeyId`), `rotation_lambda_arn` (`RotationLambdaARN`) and `name`, `description`, `created_date`, `last_changed_date`, `last_accessed_date`, `last_rotated_date`, `next_rotation_date`, `deleted_date`, `owning_service`,
  `primary_region`, `replication_status`, `tags`, `rotation_enabled` from the AWS fields of the same names in capitals. `None` if missing. Then `add_statuses`. `as_of` is the moment that dates are compared with: now in UTC, and the same one for all secrets of a Region.
- No file may be called `secrets.py`: the audit tools do not read files with that name.
