# Catalogue of the AWS services, their menu and the provider object

Requirement for [ticket 31](../pci-01r/issues/31-aws-catalogue-switch.md), written on 2026-12-29 at `54561ff88`. Its author has read the inherited files; whoever writes the code has not.
The record [aws-catalogue.json](../../tests/data/aws-catalogue.json) comes from the running program with a synthetic account. If this text and the record differ, the record is right.

**Closed files:** `ScoutSuite/providers/aws/` `services.py`, `metadata.json`, `provider.py`, `utils.py`, `facade/utils.py`; `ScoutSuite/providers/base/provider.py` and `services.py`; `ScoutSuite/providers/utils.py`; and their history. `facade/base.py` and `authentication_strategy.py` of AWS are own code from tickets 22 and 23 and can be read.
**Stays, for PCI-11:** everything in `ScoutSuite/providers/base/`, `ScoutSuite/providers/__init__.py` and `ScoutSuite/providers/utils.py`. All providers use it.

## 1. Services

53 services. This order is the order of `service_list`, of the start of the collection and of the message about available services. The number in brackets is the place in the menu group.
Every collector is made with one positional argument, the one `AWSFacade` that all of them share. Paths are below `piarun.providers.aws.resources`, and `.b.` stands for `.base.`; the program gets the classes through `ScoutSuite.bridge.aws_collectors`.

- 1 `acm` `acm.b.Certificates` (security 5); 2 `athena` `athena_audit.AthenaAudit` (analytics 2); 3 `glue` `glue_audit.GlueAudit` (analytics 3); 4 `accessanalyzer` `accessanalyzer.b.AccessAnalyzer` (security 2); 5 `awslambda` `awslambda.b.Lambdas` (compute 4)
- 6 `cloudformation` `cloudformation.b.CloudFormation` (management 1); 7 `cloudtrail` `cloudtrail.b.CloudTrail` (management 2); 8 `cloudwatch` `cloudwatch.b.CloudWatch` (management 3); 9 `cloudfront` `cloudfront.b.CloudFront` (network 5); 10 `codebuild` `codebuild.b.CodeBuild` (none)
- 11 `config` `config.b.Config` (management 4); 12 `directconnect` `directconnect.b.DirectConnect` (network 4); 13 `dynamodb` `dynamodb.b.DynamoDB` (database 1); 14 `ec2` `ec2.b.EC2` (compute 1); 15 `efs` `efs.b.EFS` (storage 2)
- 16 `elasticache` `elasticache.b.ElastiCache` (database 3); 17 `elb` `elb.b.ELB` (compute 2); 18 `elbv2` `elbv2.b.ELBv2` (compute 3); 19 `emr` `emr.b.EMR` (analytics 1); 20 `iam` `iam.b.IAM` (security 3)
- 21 `kms` `kms.b.KMS` (security 8); 22 `rds` `rds.b.RDS` (database 4); 23 `redshift` `redshift.b.Redshift` (database 5); 24 `route53` `route53.b.Route53` (network 3); 25 `s3` `s3.b.S3` (storage 3)
- 26 `ses` `ses.b.SES` (messaging 2); 27 `sns` `sns.b.SNS` (messaging 1); 28 `sqs` `sqs.b.SQS` (messaging 3); 29 `vpc` `vpc.b.VPC` (network 2); 30 `secretsmanager` `secretsmanager.b.SecretsManager` (security 9)
- 31 `apigateway` `apigateway.b.APIGateway` (network 6); 32 `opensearch` `opensearch.b.OpenSearch` (database 6); 33 `stepfunctions` `stepfunctions.b.StepFunctions` (management 7); 34 `eventbridge` `eventbridge.b.EventBridge` (messaging 4); 35 `kinesis` `kinesis.b.Kinesis` (analytics 4)
- 36 `msk` `msk.b.MSK` (analytics 5); 37 `sagemaker` `sagemaker.b.SageMaker` (analytics 6); 38 `cognito` `cognito.b.CognitoPublic` (security 4); 39 `docdb` `docdb.b.DocDBPublic` (database 2); 40 `guardduty` `guardduty.b.GuardDutyPublic` (security 7)
- 41 `ecr` `ecr_public.b.ECRPublic` (containers 1); 42 `ecs` `ecs_public.b.ECSPublic` (containers 2); 43 `eks` `eks_public.b.EKSPublic` (containers 3); 44 `inspector2` `inspector2.b.Inspector2` (security 10); 45 `securityhub` `securityhub.b.SecurityHubPublic` (security 6)
- 46 `wafv2` `wafv2.b.WAFv2Public` (security 11); 47 `backup` `backup.b.BackupPublic` (storage 1); 48 `bedrock` `bedrock.b.BedrockPublic` (security 13); 49 `macie` `macie.b.MaciePublic` (security 12); 50 `networkfirewall` `networkfirewall.b.NetworkFirewallPublic` (network 1)
- 51 `ssm` `ssm.b.SSMPublic` (management 5); 52 `identitycenter` `identitycenter.b.IdentityCenter` (security 1); 53 `organizations` `organizations.b.Organizations` (management 6)

The groups in the order of the file: analytics, management, messaging, network, compute, containers, security, database, storage.

| Condition | Facts |
|---|---|
| Not in the menu | `codebuild` is collected and counted, but has no entry in any group |
| Hidden | `efs` has the key `hidden: true` for the whole service. It is collected and joined, but not shown |
| Facades | `s3_advanced` is a facade without a service; `s3` uses it. `vpc` has no facade of its own; it uses `ec2` |
| Private modules | `cognito`, `docdb`, `ecr`, `ecs`, `eks`, `guardduty` can have a class `Cognito`, `DocDB`, `ECR`, `ECS`, `EKS`, `GuardDuty` in `ScoutSuite.providers.aws.resources.private_NAME.base`. No such module is in this repository. If there is one, it replaces the public collector, gets the same facade, and the service keeps its place. This is separate from the private facades in `facade/base.py` |
| Default, partition | No service is off by default. The catalogue has no limit for a partition. The collectors decide it with the Regions that AWS offers |
| Region selection | `iam` is the only one that does not get the name of the partition. See section 4 |

## 2. Menu (`metadata.json`)

Form: group, then service, then `resources` and `summaries`, then the name of the entry. A group can also have `summaries` of its own beside its services; that name is not a service.

Reading the table: a path starts with `services.SERVICE.`. Nothing after a name means that the path ends with the name directly there. `R` stands for `regions.id.`, `V` for `regions.id.vpcs.id.`; other text is the part before the name.
`cols` is 2 for resources and 1 for summaries if nothing else is said; "no cols" means that the key is missing. EAS is the summary `external attack surface` (with spaces), path `external_attack_surface` (with underscores).

Services with one entry and no summary: `emr`: `clusters` V; `athena`: `work_groups` R; `glue`: `regions`; `kinesis`: `streams` R; `msk`: `clusters` R; `cloudformation`: `stacks` R; `stepfunctions`: `state_machines` R; `sns`: `topics` R; `ses`: `identities` R; `sqs`: `queues` R; `eventbridge`: `buses` R; `directconnect`: `connections`; `cloudfront`: `distributions`; `awslambda`: `functions` R, no cols; `acm`: `certificates` R; `kms`: `keys` R, no cols; `secretsmanager`: `secrets` R; `dynamodb`: `tables` R, no cols; `opensearch`: `domains` R; `efs`: `file_systems` R, no cols.

| Service | Resources | Summaries |
|---|---|---|
| `sagemaker` | `notebooks` R; `domains` R; `models` R | - |
| `cloudtrail` | `regions`; `trails` R | - |
| `cloudwatch` | `regions`; `alarms` R; `metric_filters` R; `log_groups` R | - |
| `config` | `regions`; `recorders` R, no cols; `rules` R, no cols | - |
| `ssm` | `regions`; `managed_nodes` R; `patch_baselines` R; `patch_groups` R; `documents` R | - |
| `organizations` | `organizations`, cols 1; `roots`; `accounts` | - |
| `networkfirewall` | `regions`; `firewalls` R; `policies` R; `rule_groups` R | - |
| `vpc` | `network_acls` V; `vpcs` R; `flow_logs` R, no cols; `subnets` V; `peering_connections` R, no cols | - |
| `route53` | `domains` R; `hosted_zones` R | - |
| `apigateway` | `apis` R; `domains` R | - |
| `ec2` | `instances` V; `security_groups` V; `volumes` R; `snapshots` R; `network_interfaces` V, no cols, `hidden: true`; `images` R; `regional_settings` R | EAS |
| `elb` | `elbs` V; `elb_policies` R | EAS |
| `elbv2` | `lbs` V; `dns_domains` | EAS |
| `ecr` | `images` R; `repositories` R; `registry_scanning` R | - |
| `ecs` | `regions`; `clusters` R; `task_definitions` R | - |
| `eks` | `clusters` R; `access_entries` R.clusters.id | - |
| `identitycenter` | `instances` R; `permission_sets` R.instances.id; `assignments` R.instances.id.permission_sets.id; `users` R.instances.id; `groups` R.instances.id | `organization_coverage` |
| `accessanalyzer` | `regions`; `analyzers` R | - |
| `iam` | `groups`; `policies`; `roles`; `users`; `credential_reports`; `security_contacts`; `support_access` | `permissions`; `password_policy` |
| `cognito` | `identity_pools` R; `user_pools` R | - |
| `securityhub` | `regions`; `hubs` R | - |
| `guardduty` | `regions`; `detectors` R, no cols | - |
| `inspector2` | `accounts` R; `coverage` R; `members` R.organization | - |
| `wafv2` | `regions`; `web_acls` R | - |
| `macie` | `regions`; `jobs` R; `buckets` R | - |
| `bedrock` | `regions`; `guardrails` R; `enforced_guardrails` R; `agents` R; `knowledge_bases` R; `data_sources` R.knowledge_bases.id; `flows` R; `prompts` R; `inference_profiles` R; `provisioned_models` R; `model_jobs` R | - |
| `docdb` | `clusters` R; `snapshots` R | - |
| `elasticache` | `clusters` V; `parameter_groups` R; `security_groups` R, `no_exceptions: true`; `subnet_groups` V | - |
| `rds` | `instances` V; `security_groups` R, `no_exceptions: true`; `snapshots` V; `parameter_groups` R; `subnet_groups` V; `clusters` R | EAS |
| `redshift` | `clusters` V; `parameter_groups` R; `security_groups` R | EAS |
| `backup` | `regions`; `vaults` R; `plans` R; `protected_resources` R; `backup_jobs` R; `restore_jobs` R; `restore_testing_plans` R | - |
| `s3` | `buckets`; `access_points` advanced.regions.id; `directory_access_points` advanced.regions.id; `directory_buckets` advanced.regions.id; `access_grants_instances` advanced.regions.id; `access_grants_locations` advanced.regions.id; `access_grants` advanced.regions.id; `multi_region_access_points` advanced | - |

Summaries of groups: `compute` and `database` each have `external attack surface`, `cols` 1, path `service_groups.GROUP.summaries.external_attack_surface`. In the file they stand before the services of the group.

**Name and count belong together.** The menu shows the sum of all fields `NAME_count` in the data of the service. The search goes down through dictionaries, not lists, and stops in a branch where the field is found. So the name of an entry has to be the name that the collector counts, and it is always the last part of the path.

### Who reads which key

| Reader | Keys | Remark |
|---|---|---|
| `BaseProvider`, after the rules | `path`, `hidden` of a service | Fills `count` and the other added keys, see below |
| Sidebar, `partials/metadata.html` | names, `path`, `count`, `hidden` of a service and of a resource | Also knows a key `risks`, which no AWS entry has. An entry without a count is shown as "(0)" without a link |
| Page "Resources Details" and its CSV, `partials/resources_details.html` | names, `count` | Only entries with a count |
| Lists at the left, `partials/**/left_menu_for_*.html` | `count` | "Show all" |
| `scoutsuite.js` | `path`, `cols` of every entry in every section | Makes one page template for each entry, also a hidden one. `cols` 1: details only. 2 or missing: details and a list at the left. The path decides which list: `.vpcs.id.`, then `.regions.id.`, else the plain one |
| `ScoutSuite/bridge/gaps.py` | names of services | Reads the **file** at `metadata_path`, not the attribute. A gap with an unknown name counts for the whole account |
| `ScoutSuite/core/evidence_snapshot.py` | names of services | Reads the AWS file at its fixed place |
| `tools/verify_distribution.py` | names, through `gaps.py` | From the installed package |
| Tests | names, `path`, `cols` | 18 test files and `tests/fixtures.py` read the file |

- Nobody reads `no_exceptions`. It is on `elasticache.security_groups` and `rds.security_groups` only and can go.
- `resources_count` of the dashboard does **not** come from the menu. It adds the fields `*_count` at the top of each service, without those in `NON_INVENTORY_COUNT_KEYS`.
- The findings export and the coverage matrix do not read the menu.

### Callbacks: all can go

The file has 17 `callbacks` keys: on the resources `emr.clusters`, `cloudformation.stacks`, `vpc.network_acls`, `vpc.flow_logs`, `vpc.peering_connections`, `ec2.instances` (an empty list), `ec2.network_interfaces`, `elb.elbs`, `elbv2.lbs`, `awslambda.functions`, `elasticache.clusters`, `rds.instances`, `redshift.clusters`, `efs.file_systems`, and on the summaries of `ec2`, `compute` and `database`.

- They named joining steps that ticket 30 replaced. The order of the steps is now in `piarun/providers/aws/steps/order.py`.
- The only reader is the `preprocessing` of `BaseProvider`. `AWSProvider` replaces that method and does not call it. The methods that the callbacks name do not exist any more; only `merge`, on the two groups, is still known to the base. No JavaScript, template, tool or test reads them.
- They are written into every report today. Removing them makes the report smaller and changes nothing on a page. A saved report can still have them; they must do no harm.
- The code of the base stays. The files of the other providers have no callbacks, but the base visits their entries.

### What the program adds, and the form in the report

After the rules have run, each resource entry of a service that is in `service_list` and not hidden gets `full_path` (the same as `path`), `script` (the path without its parts `id`) and `count`. Values that are there already stay, except `count`. Nobody reads `full_path` and `script`; the shared base adds them. Summaries, hidden services and services that were not scanned get nothing.

The whole menu is the key `metadata` of the results, in JSON and in SQLite. All dictionaries of the results are written with sorted keys. So **the report shows groups, services and entries in alphabetical order**, and the order of the file has no effect there.

| Case | Behaviour |
|---|---|
| Service in the menu, not scanned | It stays in the menu, and every entry shows "(0)" |
| Service scanned, not in the menu | It is collected, evaluated and in the summary of the dashboard. It has no menu entry and no resource pages |
| Service without `resources` | No counts. No error |
| Entry without `path` | `KeyError` after the rules, and the scan ends with exit code 108 |
| Group without services | An empty group is shown |
| File missing or no JSON | The provider object is not made; exit code 102 |

## 3. Provider object: `ScoutSuite.providers.aws.provider.AWSProvider`

A subclass of `BaseProvider`. `get_provider('aws', …)` finds it by module and class name.

**Constructor:** `profile='default'`, `report_dir=None`, `timestamp=None`, `services=None`, `skipped_services=None`, `result_format='json'`, and any other keywords. Of those only `credentials` and `fetch_local` are used. Others must be accepted, because `get_provider` also passes the options of other providers. `get_provider` always passes `profile`, so without a profile it is `None` and not `'default'`. The command line does not pass `result_format`.

| Attribute | Value | Set |
|---|---|---|
| `metadata_path` | Text, absolute path of the menu file | Before the base |
| `sg_map`, `subnet_map` | Empty dictionaries; places of groups and subnets | Constructor; replaced by `preprocessing` |
| `profile`, `environment` | Both the profile | Constructor |
| `services_config` | The class `AWSServicesConfig`, looked up by its name in the module when the object is made | Constructor |
| `provider_code`, `provider_name` | `'aws'`, `'Amazon Web Services'` | Constructor |
| `result_format`, `credentials` | As given; `credentials` is `None` if missing | Constructor |
| `partition`, `account_id` | Asked from AWS, one request each, partition first | Constructor |
| `services` | First the service configuration (section 4), after `fetch` a plain dictionary: service to data | Base constructor, `fetch` |
| `service_list` | Selected services as a list, in the order of section 1 | Base constructor; `--update` adds to it |
| `metadata`, `last_run` | The menu; `None` until `postprocessing` | Base |
| `_regions_limited` | Whether Regions were chosen or excluded. Missing until `fetch`, and in a saved report. Private, so not in the report | Base, `fetch` |
| `service_groups` | Attack surfaces of the groups `compute` and `database` | `preprocessing`; does not exist before |

The attributes are the report: every public one is written, except `credentials`, `profile`, `metadata_path` and `services_config`. A new public attribute is a new key of the results.

**Account:** with `fetch_local`, nothing is asked: `partition` is `'aws'`, `account_id` is `'local-account-id'`, and `services` is an object that has only `credentials=None`, so that the base makes no service configuration. Else, with credentials that have a `session`, both are asked. Else `partition` and `account_id` of the credentials are taken, or the two values above. This third case ends with `AttributeError` as soon as the real service configuration is made, because its facade needs a session.

**Class constants**, read from the class and from objects:

- `COLLECTION_SCOPE_ALIASES`, SDK name to service: `lambda` awslambda, `apigatewayv2` apigateway, `kafka` msk, `cognito-idp` and `cognito-identity` cognito, `events` eventbridge, `macie2` macie, `network-firewall` networkfirewall, `bedrock-agent` bedrock, `route53domains` route53, `s3control` s3. Readers: `BaseProvider`, `bridge/gaps.py`, `core/earlier_run.py`, `core/logged_errors.py`, `core/findings_report.py`. `piarun/providers/aws/coverage_matrix.py` has its own, longer list `SCOPE_ALIASES` with the same pairs and four more.
- `NON_INVENTORY_COUNT_KEYS`: `('regions_count', 'dns_domains_count')`. DNS observations are no AWS resources.

**Own methods:**

| Method | Result |
|---|---|
| `get_report_name()` | `aws-PROFILE` if there is a profile, else `aws-ACCOUNT` if there is an account, else `aws` |
| `preprocessing(ip_ranges=None, ip_ranges_name_key=None)` | `None`. Hands the provider and both arguments to `join_services_of` of `ScoutSuite/bridge/aws_steps.py`. Main calls it with positions |

**From the base, unchanged:** `fetch(regions, excluded_regions, partition_name)` (async), `postprocessing(current_time, ruleset, run_parameters)`, `recursive_get_count`, `manage_object`, the loading of the menu, the choice of services, and the dashboard summary with its status.

- **Choice of services** (base): no list means all. The exclusion wins. The order of the user has no effect. An unknown name gives a message with the available names and is ignored; if only unknown names are given, nothing is scanned.
- **Services that were not chosen** are made all the same. They are empty dictionaries in the results.
- **Errors:** an error in the constructor goes on to the caller (exit code 102), one in `preprocessing` too (105). `fetch` catches the failure of a single service: it is the gap `ServiceFetchFailed` of that service.
- **Saved report (`--local`):** the constructor gives an empty `service_list`. Then every key of the saved file is set as an attribute of the object, also `metadata`, `service_list`, `account_id` and `environment`. So the saved menu is shown, not the present one, and only its counts are new. The names of services for gaps still come from the present file.
- **`--services` with `--local`** is ignored, with the wrong message that the service does not exist.
- **`--list-services`** needs a sign-in. It shows the public names of the service configuration in alphabetical order. With `--local` it shows none.

## 4. Service configuration: `ScoutSuite.providers.aws.services.AWSServicesConfig`

A subclass of `BaseServicesConfig`. Constructor: `credentials=None` and any keywords, which are ignored. The provider calls it with `credentials` as one positional argument.

- It makes one `AWSFacade(credentials)`, which asks for account and partition again (two requests), and then every collector.
- **Its instance attributes are the services.** The base takes all of them except `credentials`, in the order in which they were set. So there must be no other instance attribute, not even a private one or the facade. `credentials` has to be there. There must be no other public class attribute or method than `fetch`, or `--list-services` shows it.
- `_is_provider(name)` is true for `'aws'` only. The base then gives each collector except `iam` the argument `partition_name` and asks AWS for it each time: one STS request for each service.
- `fetch(services, regions, excluded_regions)` (base) reads all chosen services at the same time. A collector gets `regions` and `excluded_regions` only if they are not empty. After `fetch_all`, the base calls `finalize` if the collector has it: `cloudtrail`, `cloudwatch`, `config`, `iam`, `s3`.
- STS requests of a complete scan: 1 sign-in, 2 provider, 2 facade, 52 services. The collection records of ticket 104 count them (6 for one service).
- Names of services for messages are in `ScoutSuite/utils.py`, those of the pages in `scoutsuite.js`. They are not part of the catalogue.

## 5. Sign-in: `ScoutSuite.providers.aws.authentication_strategy`

Own code; nothing to replace. [Section 2 of the sign-in requirement](sign-in-requirement.md) is its contract. Two names must stay importable from this module:

| Name | Contract | Users |
|---|---|---|
| `AWSAuthenticationStrategy()` | `authenticate(profile, aws_access_key_id, aws_secret_access_key, aws_session_token, **others)`, all optional, also by position. Returns `AWSCredentials`. Any failure is an `AuthenticationException` with the text of the error | The factory of the base, by its name; kubernetes, for a cluster of type `eks`, without arguments: the default chain |
| `AWSCredentials(session)` | Attribute `session` | kubernetes: as a type and for `isinstance`; its EKS facade uses `session.region_name` and `session.client('eks', region)` |

## 6. Two helper modules

### `ScoutSuite/providers/aws/utils.py`

One function, `is_throttled(exception)`. Users: `ScoutSuite/providers/utils.py`, so every provider imports this module at start, and `tests/test_utils.py`. No AWS module uses it. The shared `is_throttled` asks this one and then the one of GCP. It is asked only by the shared `run_concurrently` when a caller allows more than one attempt. No caller in the program does; `tests/test_m04_bounds_and_retries.py` does.

The result is `True` or `False`. The codes are compared with upper and lower case: `Throttling`, `ThrottlingException`, `ThrottledException`, `RequestThrottledException`, `TooManyRequestsException`, `ProvisionedThroughputExceededException`, `TransactionInProgressException`, `RequestLimitExceeded`, `BandwidthLimitExceeded`, `LimitExceededException`, `RequestThrottled`, `SlowDown`, `PriorRequestNotComplete`, `EC2ThrottledException`. They are the list of botocore, which is why [NOTICE.md](../../NOTICE.md) names this file. If the list moves or goes, that row changes too.

| `exception.response` | Text of the exception | Result |
|---|---|---|
| `Error.Code` is one of the codes | any | `True` |
| `Error.Code` is something else or `None`; or `response` is missing, `None`, empty or without `Error` | contains one of the codes anywhere | `True` |
| The same | contains none | `False` |
| `Error` has no `Code`, or is no dictionary | any, also one with a code | `False`, and one logged error; nothing is raised |
| Any object without `response`, such as `None` or a text | its text is searched | `False` for `None` |

### `ScoutSuite/providers/aws/facade/utils.py`

**It has no user left.** `ScoutSuite/providers/do/facade/spaces.py` imports `AWSFacadeUtils` from it and never uses the name. DigitalOcean makes its clients itself, with its own address for each Region, and lists buckets with one request without pages. No test and no other module imports the file. So nothing has to be written: the import in `spaces.py` goes, and the file goes. Also remove its entry in `tools/ratchet/baseline.json`.

The name `AWSFacadeUtils` of `ScoutSuite.bridge.aws_base` has the same methods for other callers. Settings of the clients are the same (5 s to connect, 30 s to read, 3 attempts, one client for each run, service and Region; `None` and a gap if it cannot be made), and so are the arguments and results of a complete read. Neither can use an own endpoint address, which DigitalOcean needs. The differences of piarun:

- After a refusal, a timeout or a bad page it keeps the pages before it, in an `IncompleteList`; the old module loses them. Any other error after good pages is a gap with those pages; the old module raises it. On the first page both raise it.
- It counts answers in every run, the old module only in a run of AWS. A status from 300 to 399 without a code is a failure; in the old module it is a success.
- `IncompleteList` is another class, so `isinstance` does not match between the two. Messages come from `report_failure` and have other texts.

## 7. Names that tests and tools use

| Name | Used by |
|---|---|
| `ScoutSuite.providers.aws.provider.AWSProvider` | 18 test files, 2 tools (`verify_p5_phase2_pipeline.py`, `verify_report_e2e.py`), `core/findings_report.py` |
| `…aws.provider.AWSServicesConfig`, patched | 12 test files, the same 2 tools. The replacement is called as `f(credentials)` and returns an object whose attributes are `credentials` and the services |
| `…aws.provider.get_aws_account_id`, patched | 13 test files, the same 2 tools |
| `…aws.provider.get_partition_name`, patched | 12 test files, the same 2 tools |
| `…aws.services.AWSServicesConfig`, the module `services` | `tests/test_m10_q_consolidation.py`, `tests/test_aws_preflight.py` |
| `…aws.facade.base.AWSFacade` | `tests/test_aws_facade.py`, `tests/test_m06_regions.py` |
| `…aws.facade.base.get_aws_account_id` and `get_partition_name`, patched | `tests/test_aws_provider.py` |
| `…aws.authentication_strategy.AWSCredentials` | `tests/test_aws_provider.py` |
| `…aws.utils.is_throttled` | `tests/test_utils.py` |
| The file `ScoutSuite/providers/aws/metadata.json` | 18 test files, `tests/fixtures.py`, `tests/test_bridge_gaps.py`, `tests/rule_runs.py`, `tests/rule_data/judging.py` |

**Three tests read the source text of `services.py`** and look for one assignment for each service in the constructor. A table breaks them, although the program is right. They need the names from the running object instead: `tests/fixtures.py` (`provider_catalog`, compared with `tests/data/provider-catalogs.json`; it also does this for Azure and GCP), `tests/test_m10_q_consolidation.py` and `tests/test_aws_preflight.py`. `provider_catalog` also reads the menu as a file: `metadata_services` in its record has `summaries` as a name, and not `codebuild`.

## 8. Odd or unclear *(open questions)*

1. *(open question)* `codebuild` has no menu entry, so its projects cannot be opened in the report. `evidence_snapshot.py` does not know the name either, so a gap of `codebuild` makes a snapshot incomplete without its reason. Forgotten, or on purpose?
2. *(open question)* `efs` is hidden, and there is no page template for it. Its file systems are only in the data.
3. *(open question)* `elasticache` has an attack surface in the data and in the group `database`, but no summary entry of its own. `rds` and `redshift` have one.
4. *(open question)* No page template has the name of these paths: all four of `networkfirewall`; `directconnect.connections`; `ecr.images`; `regions` of `ecs`, `securityhub`, `wafv2` and `backup`; the three of `organizations` (theirs end with `.id`); the summary `organization_coverage` of `identitycenter`. Found by comparing names; not tried in a browser. Hidden entries (`ec2.network_interfaces`, `efs.file_systems`) have none either.
5. *(open question)* A private collector that fails to import is hidden today: the public one is used without a message. A name error in its constructor is hidden too. The private facades already say so (ticket 22). Recommended: the same rule, only the absence of the module is expected.
6. *(open question)* A service that was not scanned can be shown as "not in use", because its data are empty. The coverage matrix corrects it for services that the user skipped or that have rules, but not for one without rules that `--services` left out. The status is made in the shared base.
7. *(open question)* `--local --services X` ignores the choice and says that X does not exist.
8. *(open question)* `environment` is the profile name and is written into the report, while `profile` is left out as private.
9. *(open question)* 52 of the 57 STS requests of a scan ask for the same partition. That is in the shared base; the provider knows the answer. Fewer requests change the collection records.
10. *(open question)* `COLLECTION_SCOPE_ALIASES` and `SCOPE_ALIASES` are two lists. `logs` and `elasticloadbalancing` are only in the second one.

## Done when

- A test compares the new catalogue with `tests/data/aws-catalogue.json`: services in order, groups, menu, collectors and facades. `no_exceptions` may be missing, if that is decided and named.
- The tests of section 7 pass, with changes only for the three that read source text. Records of collection and joining are equal, with the same number of requests.
- A saved report of today opens and is evaluated again with the same result.
