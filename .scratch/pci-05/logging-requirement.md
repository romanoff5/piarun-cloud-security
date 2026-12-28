# Logging and configuration: what is left to write

Requirement for [ticket 28](../pci-01r/issues/28-aws-collectors-logging.md), written on 2026-12-28. Its author has read the inherited files; whoever writes the code has not.
The [requirement of the base](base-requirement.md) names files that stay closed, and its rules hold here too. The [conditions for every ticket](../pci-01r/spec.md#conditions-for-every-ticket) hold as well.

**Closed, with their Git history:** everything in `ScoutSuite/`, the same files of upstream, and `.claude/`, which can hold older copies. Searches leave these folders out.

Own code of the owner is already in the files named here and is **not written again**: use it and leave it. Only the parts called "missing" are missing.

## For all services

The sections "For all services" of the [network requirement](network-requirement.md#for-all-services) and the [storage requirement](storage-requirement.md#for-all-services) hold here too. Look at `facade/redshift.py`, `facade/dynamodb.py`, `facade/details.py`,
`resources/redshift/` and `resources/rds/groups.py` for the style. `list_or_gap` of `facade/ec2_lists.py` is "the usual gap".

- `finalize()` is async and has no arguments. A scan calls it after everything was read. `self['regions']` holds a dictionary for each Region, and in it the children by their names.
- A field called "necessary" is read in a way that raises if it is missing. That is how it is today; what follows from it is a question for the owner.
- Methods named in quotation marks are used by tests under these names, some on an object that was made with `__new__` and has only the attributes that the text names.

Requests: not more than named here.

## 1. CodeBuild

`tests/contract/test_aws_codebuild.py` says what it does. All files are missing: `facade/codebuild.py` with `CodeBuildFacade`, `resources/codebuild/__init__.py` (empty), `base.py` with `CodeBuild`, a `Regions` for `codebuild` with the child `build_projects` (`BuildProjects`), `build_projects.py`.

- `get_projects(region)`: the names from `ListProjects`, key `projects`, with the usual gap; then for each name "_get_project_details(name, region)", in the order of the names. The result is one list of projects.
- "_get_project_details(name, region)": the answer of `BatchGetProjects` for `names=[name]`, a dictionary with the list `projects`. It is empty if the project was deleted meanwhile. After a failure: gap `record_listing_failure('codebuild', error, 'BatchGetProjects', region)`, a message, and
  `{'projects': [{'name': name, 'details_collection_status': 'failed'}]}`: the project stays with what is known (X-45).
- **`BuildProjects(facade, region)`**, ID is the ARN: `id` and `arn` (`arn`), `name`. Only if there is a `vpcConfig`: `vpc` (`vpcId`), `subnets`, `security_groups` (`securityGroupIds`), `None` if missing in it. Only if the details failed: `details_collection_status`, and the ARN is made here: `codebuild`, the owner of the facade, `project`, with the name.

## 2. CloudFormation

`tests/contract/test_aws_cloudformation.py` says what it does. All files are missing: `facade/cloudformation.py` with `CloudFormationFacade`, `resources/cloudformation/__init__.py` (empty), `base.py` with `CloudFormation`, a `Regions` for `cloudformation` with the child `stacks` (`Stacks`), `stacks.py`.

- `get_stacks(region)`: `ListStacks`, key `StackSummaries`, with the usual gap. Stacks with the `StackStatus` `DELETE_COMPLETE` are left out. Then three details, each one request for the `StackName`:

| Detail | Operation | Field | After a failure |
|---|---|---|---|
| "_get_and_set_description(stack, region)" | `DescribeStacks` | Every field of the first of the `Stacks` goes into the stack; `description_collection_status`: `complete` | The status is `failed`; gap `DescribeStacks` with the Region, and a message. If the error has `does not exist` in its text, the stack was deleted meanwhile: a warning in place of both |
| Template | `GetTemplate` | `template`: `TemplateBody`. The SDK delivers a dictionary for a template in JSON and text for one in YAML | `template` is `None`, and a message. No message if the error has `is not ready` in its text; a warning is fine |
| Policy | `GetStackPolicy` | `policy`: the `StackPolicyBody`, read as JSON. The field is missing if the stack has none | The field is missing, and a message |

- **`Stacks(facade, region)`**, "_parse_stack(raw)", ID `get_non_provider_id(name)`: all fields, with `id` and `name` in place of `StackId` and `StackName`, without `DriftInformation` and `template`, and:
  `arn` (the same as `id`), `drifted` (whether `StackDriftStatus` in the `DriftInformation` is `DRIFTED`), `termination_protection` (`EnableTerminationProtection`, false if missing), `notificationARNs` (`NotificationARNs`, `[]` if missing), `deletion_policy`. The two original fields stay too.
  Necessary: `StackId`, `StackName`, `DriftInformation` with its status, `template`, which can be `None`.
- `deletion_policy`: true if every entry of the `Resources` of the template has a `DeletionPolicy` and none is `Delete`. `Resources` is necessary. An entry can be a list (`Fn::ForEach`); it counts as one without a policy. False for a template that is text, true for `None`. Both are as today and an open question; one comment in the code says so.

## 3. AWS Config

`tests/contract/test_aws_config.py` says what it does.

| File in `piarun/providers/aws/` | There | Missing |
|---|---|---|
| `facade/config_recorders.py` | Everything: `ConfigRecordersFacade` with `get_recorders(region)`, `recorder_inventory_status` and "_issue(reason)", which leaves a gap `partial` of `config` without a Region | Nothing |
| `resources/config/recorder_fields.py`, `collection_status.py`, `__init__.py` | Everything: `recorder_fields(raw)`, `add_collection_status(facade, regions)` | Nothing |
| `facade/config.py` | – | `ConfigFacade`, on top of `ConfigRecordersFacade` |
| `resources/config/base.py`, `recorders.py`, `rules.py` | – | `Config`, a `Regions` for `config` with the children `recorders` (`Recorders`) and `rules` (`Rules`), in this order; these two |

- `get_rules(region)`: `DescribeConfigRules`, key `ConfigRules`. If it raises: "_issue('ConfigRules')", a message, and `[]`. That is not the usual gap.
- `Config.finalize()`: `add_collection_status` for the facade and the Regions.
- **`Recorders(facade, region)`**, "_parse_recorder(raw)", ID `get_non_provider_id(name)`: `name`, `region` (that of the class) and the `recorder_fields(raw)`. The method uses only `region` of the object.
- **`Rules(facade, region)`**, "_parse_rule(raw)", ID `get_non_provider_id(name)`. Only these fields, `None` if missing: `id`, `arn`, `name`, `state` from `ConfigRuleId`, `ConfigRuleArn`, `ConfigRuleName`, `ConfigRuleState`; `description`, `scope`, `source`, `input_parameters`, `maximum_execution_frequency` from the AWS fields of the same names in capitals.

## 4. CloudWatch

`tests/contract/test_aws_cloudwatch.py` says what it does.

| File in `piarun/providers/aws/` | There | Missing |
|---|---|---|
| `facade/cloudwatch.py` | Everything: `CloudWatchFacade` with `get_alarms`, `get_metric_filters`, `get_log_groups`, each for a Region | Nothing |
| `resources/cloudwatch/log_groups.py`, `alarm_actions.py`, `security_alerting.py`, `__init__.py` | Everything: `LogGroups`, `monitoring_action_status(raw_alarm)`, `add_alerting_status(facade, name, region)` with the name of a Region and its dictionary | Nothing |
| `resources/cloudwatch/base.py`, `alarms.py`, `metric_filters.py`, `filter_patterns.py` | – | `CloudWatch`, a `Regions` for `cloudwatch` with the children `alarms` (`Alarms`), `metric_filters` (`MetricFilters`), `log_groups` (`LogGroups`), in this order; `Alarms`; `MetricFilters`; the patterns |

- **`Alarms(facade, region)`**, "_parse_alarm(raw)", ID `get_non_provider_id(arn)`: all fields, with `arn` and `name` in place of `AlarmArn` and `AlarmName`, both necessary, without `AlarmConfigurationUpdatedTimestamp`, `StateReason`, `StateReasonData` and `StateUpdatedTimestamp`, which change all the time, and with `monitoring_action_status`.
- **`MetricFilters(facade, region)`**, ID `get_non_provider_id` of the name and the creation time as one text without a space: only `id`, `name` (`filterName`), `creation_time`, `pattern` (`filterPattern`), `metric_transformations`, `log_group_name` from the AWS fields of these names in camel case, `None` if missing. ARN: `cloudwatch`, an **empty** account, `metric-filter`, with the name.
- **`filter_patterns.py`**: what the CIS AWS Foundations Benchmark asks to watch: 14 categories, each with one pattern. `PATTERNS` of the test lists them in the right order. A filter counts only if its text is exactly this one. Build the repeating patterns from the names of their events.
- `CloudWatch.finalize()`: in each Region `metric_filters_pattern_checks`: `{category: whether a filter of the Region has its pattern}`, always all categories. A filter with a known pattern gets the category at the end of its list `security_pattern_categories`; the others do not get this field. `pattern` is necessary.
  Then `add_alerting_status` for the Region, which needs these lists.

## 5. CloudTrail

`tests/contract/test_aws_cloudtrail.py` says what it does.

| File in `piarun/providers/aws/` | There | Missing |
|---|---|---|
| `facade/cloudtrail_history.py`, `cloudtrail_details.py` | Everything: `CloudTrailDetailsFacade(session=None)` with "_record_collection_failure(error, reason)", which leaves the gap, and the details "_get_and_set_status(trail, region)" and "_get_and_set_selectors(trail, region)" | Nothing |
| `resources/cloudtrail/root_write_events.py`, `event_logging.py`, `collection_status.py`, `__init__.py` | Everything: `RootWriteEvents`, `add_event_logging(trail)`, `add_collection_status(facade, regions)` | Nothing |
| `facade/cloudtrail.py` | – | `CloudTrailFacade`, on top of `CloudTrailDetailsFacade` |
| `resources/cloudtrail/base.py`, `trails.py` | – | `CloudTrail`, a `Regions` for `cloudtrail` with the children `trails` (`Trails`) and `root_write_events` (`RootWriteEvents`), in this order; `Trails` |

- `get_trails(region)`: `trailList` of `DescribeTrails`, one request without parameters or pages, then both details. `trail_inventory_status` is an attribute of the facade, `{Region: status}`: `unknown` while it reads, `complete` afterwards.
  If it fails: "_record_collection_failure(error, 'DescribeTrails')", a message, `[]`, and the status `denied` for the error codes `AccessDenied`, `AccessDeniedException` and `UnauthorizedOperation`, otherwise `failed`. Without a client: the same with `RuntimeError('client')`, but without a message.
- **`Trails(facade, region)`**, "_parse_trail(raw)", ID `get_non_provider_id(name)`. The method uses only `region` of the object. Every trail has `name` (`Name`, necessary), `arn` (`TrailARN`), `is_organization_trail` (`IsOrganizationTrail`) and `home_region` (`HomeRegion`), `None` if missing.
  - A trail with a true `IsMultiRegionTrail` whose `HomeRegion`, then necessary, is another Region is shown whole there. Here it has only the four fields, `HomeRegion`, `TrailARN`, and `scout_link`: `services.cloudtrail.regions.HOME.trails.ID`.
  - Any other trail has all fields without `Name` and `S3BucketName`; `bucket_id`: `get_non_provider_id` of the `S3BucketName`, which is necessary; `IsMultiRegionTrail` and `LogFileValidationEnabled`, false if missing. At the end `add_event_logging(trail)`.
- `CloudTrail.finalize()`: `add_collection_status` for the facade and the Regions. Then for the service: `IncludeGlobalServiceEvents`, whether at least one trail records global services, and `DuplicatedGlobalServiceEvents`, whether more than one does. Those are trails with a true `IncludeGlobalServiceEvents`, which is necessary, and a true `IsLogging`.
  A trail with a `HomeRegion` other than the Region that lists it is not counted.

## 6. Repairs

A second step, in commits of its own, approved by the owner on 2026-12-28 (E-59): X-62, X-63 and X-64 of [DISAGREEMENTS](../../docs/pci/PCI-02/DISAGREEMENTS.md). This section comes before the sections above where they say otherwise.
Nothing that is unknown may look clean, and nothing unknown is a finding: `None` means unknown, and the rules treat it so. An account that AWS answers completely has the same results, apart from X-63.

- **X-62, stacks.** Only `StackName` and `template` are necessary. `id` and `arn` are `None` without `StackId`; `drifted` is `None` without `DriftInformation` or without its status.
- **X-62, trails.** Only `Name` is necessary. `bucket_id` is `None` without `S3BucketName`. A trail with a true `IsMultiRegionTrail` but without `HomeRegion` is shown whole. A missing `IncludeGlobalServiceEvents` stays missing.
- **X-62, `CloudTrail.finalize()`.** It is unknown whether a trail records global services if its `IncludeGlobalServiceEvents` is missing, if its `IsLogging` is `None`, or if it has a true `IsMultiRegionTrail` but no `HomeRegion`, because then every Region lists it. It does not record them if one of the first two is false, whatever the other one is.
  `IncludeGlobalServiceEvents` (at least one trail) and `DuplicatedGlobalServiceEvents` (at least two) are true if enough trails record them, false if there are too few even with all the unknown ones, and otherwise `None`.
- **X-63, `deletion_policy`.** `None` if the template is `None`, is text (YAML is not read), or has no `Resources`. An entry whose name begins with `Fn::` (`Fn::ForEach::…`, `Fn::Transform`), one that is not a dictionary, and a `DeletionPolicy` that is not text (a function such as `Ref`) are not judged. False if a judged resource has no `DeletionPolicy` or `Delete`. Otherwise `None` if something was not judged, and true if everything was.
- **X-64, CloudWatch lists.** The facade (own code, repaired separately) keeps the pages before a failure, and the status of the list stays `unknown`. `metric_filters_pattern_checks` is therefore `None` in place of false for each category without a filter if the list of metric filters of the Region is not `complete`
  in `metric_filter_collection_status` of the facade, which can lack this attribute or the Region. A filter that was read counts as before.

A third step, approved by the owner on 2026-12-28 (E-61): X-66 and X-67.

- **X-66, `CloudTrail.finalize()`.** A Region whose `trails_inventory_status` is not `complete` can have any number of further trails. If there is one, `IncludeGlobalServiceEvents` and `DuplicatedGlobalServiceEvents` are true if enough of the trails that were read record global services, and otherwise `None`, never false.
- **X-67, stacks.** If `description_collection_status` is not `complete`, `termination_protection` is `None` without `EnableTerminationProtection`, and `notificationARNs` is `None` without `NotificationARNs`. With a complete description they are false and `[]` as before.
