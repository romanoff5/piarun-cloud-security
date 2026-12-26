# Names, sign-in and the services of an account

Requirement for the rest of [ticket 22](../pci-01r/issues/22-provider-runtime.md) and for [ticket 23](../pci-01r/issues/23-aws-authentication.md), written on 2026-12-26. Its author has
read the inherited files; whoever writes the code has not. The [requirement of the base](base-requirement.md) names the files that stay closed, and its rules hold here too.
**Also closed:** `ScoutSuite/providers/base/authentication_strategy_factory.py`, and the history of `ScoutSuite/providers/aws/authentication_strategy.py` and `facade/base.py`, which are deleted for this.

## 1. Names and identity, in `piarun/providers/aws/`

`tests/contract/test_aws_names.py` says what they do. All are exported by `piarun.providers.aws` and by `ScoutSuite/bridge/aws_base.py`.

| Name | Contract |
|---|---|
| `format_arn(partition, service, region, account_id, resource)` | The ARN. Parts are used as they are; the caller writes `type/id` as the resource. The old helper had the type as a sixth parameter |
| `get_name(source, target, default_key)` | Sets `target['name']` and returns it: the last tag `Name` with a value, or `source[default_key]` |
| `get_keys(source, target, keys)` | Copies each key; `None` if it is missing |
| `ec2_classic` | `'EC2-Classic'`, the place of resources without a VPC. The name of the constant stays |
| `get_caller_identity(session)` | One request `sts:GetCallerIdentity` |
| `get_aws_account_id(session)`, `get_partition_name(session)` | From the ARN of the identity, one request each. The number of requests does not change in this ticket |
| `normalize_policy_statements` | Own code, already in `policies.py`. Only export it |
| `build_region_list` | Own code, already in `region_list.py`. Missing there: `selected(regions, chosen, excluded)`, the Regions that the user wants, in their order. An empty or missing choice means all, an empty or missing exclusion none; the exclusion wins |

## 2. Sign-in, in `piarun/providers/aws/sign_in.py`

`tests/test_aws_sign_in.py` says what it does, through `ScoutSuite/providers/aws/authentication_strategy.py`. That file is a thin adapter: the class `AWSAuthenticationStrategy(AuthenticationStrategy)` with
`authenticate(profile=None, aws_access_key_id=None, aws_secret_access_key=None, aws_session_token=None, **kwargs)`, and the class `AWSCredentials(session)` with the attribute `session`. `AuthenticationStrategy` and
`AuthenticationException` come from `ScoutSuite.providers.base.authentication_strategy`; that module may be imported and not read. The exception takes one argument, the original error, and `str()` gives its text.

- **Sources, in this order:** the named profile; access key ID and secret, with the session token if there is one; the default chain of the SDK. Arguments that have no value are not passed to `boto3.Session`.
- **Checked at once:** AWS is asked once who signed in. A failure of any step is an `AuthenticationException` with the text of the error, and the scan ends with exit code 101.
- **Secrets:** no key, secret or token reaches a message, a log or the text of an object.
- **Product name:** requests of the session name the product: `user_agent_name`, `user_agent_version` and `user_agent_extra` of the inner botocore session get the values that the adapter passes in
  (`'Piarun Cloud Security'`, `ScoutSuite.__version__`, `ScoutSuite.utils.get_user_agent()`). boto3 has no public way to change them for an existing session.
- **Libraries:** the loggers `botocore`, `botocore.auth` and `urllib3` report errors only.
- **Half of a key (X-44, E-53):** without a profile, a key ID without a secret, the other way round, or a session token without both is an error that names what is missing. No session is made and no request is sent.

## 3. The services of an account: `ScoutSuite/providers/aws/facade/base.py`

The class `AWSFacade(credentials)`, a subclass of `AWSBaseFacade`. `tests/test_aws_facade.py` holds the table: attribute, module, class and arguments. It stays in ScoutSuite until its services move.

- Attributes: `session`, `owner_id` (the account) and `partition`, asked in this order, and one for each service.
- `build_region_list(service, chosen_regions=None, excluded_regions=None, partition_name='aws')`, async, with positional use, hands on to `build_region_list` of the base with its session.
- Six services can have a private module `<name>_private` in the same folder that is not in this repository. If it is there, its class replaces the public one and gets the session only. A module that exists and fails
  to import must not be hidden: only its absence is expected.
- A table and not a list of assignments, so that a service is one line.

## Done when

- All tests named here and `tests/test_m06_regions.py`, `tests/test_utils.py`, `tests/test_aws_provider.py` pass, with changed paths only.
- Records of collection and default outputs are equal, with the same number of requests.
