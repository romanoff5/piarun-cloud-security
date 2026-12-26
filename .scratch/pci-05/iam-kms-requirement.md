# IAM and KMS: what is left to write

Requirement for [ticket 25](../pci-01r/issues/25-aws-collectors-iam-kms.md), written on 2026-12-26. Its author has read the inherited files; whoever writes the code has not.
The [requirement of the base](base-requirement.md) names the files that stay closed, and its rules hold here too. The [conditions for every ticket](../pci-01r/spec.md#conditions-for-every-ticket) hold as well.

**Also closed, with their history:** `ScoutSuite/providers/aws/facade/iam.py` and `kms.py`, everything in `ScoutSuite/providers/aws/resources/iam/` and `ScoutSuite/providers/aws/resources/kms/`, and the same files of other
providers and of upstream.

Own code of the owner is already in the files named here and is **not written again**. Only the parts below are missing. Use the names of `piarun.providers.aws`, `every_page` of
`facade/listings.py`, and `report_failure`. Look at `facade/listing.py` and `resources/macie/base.py` for the style.

## 1. KMS

`tests/contract/test_aws_kms.py` says what it does. `tests/test_p5_kms_grants_completeness.py` and `tests/test_m06_kms_rotation.py` hold the names of methods; their paths change later.

| File | There | Missing |
|---|---|---|
| `facade/kms_grants.py` | Everything | Nothing |
| `facade/kms.py` | `_policy_facts` | The class `KMSFacade(KMSGrantsFacade)` |
| `resources/kms/key_facts.py` | Everything | Nothing |
| `resources/kms/grants.py` | `account_of`, `Grants.fetch_all` | The constructor and `_parse_grant` |
| `resources/kms/keys.py` | – | `Keys` |
| `resources/kms/base.py` | – | `KMS`, a `Regions` for `kms` with the child `(Keys, 'keys')` |

**`KMSFacade`**

- `async get_keys(region)`: every key of `ListKeys` as AWS returns it (`KeyId`, `KeyArn`), and in the same mapping three details, one request each for a key, read side by side:
  - `GetKeyPolicy` with the policy name `default`: what `_policy_facts` makes of `Policy`. If it fails, `policy_collection_status` is `failed` and `policy` is not set.
  - `DescribeKey`: the whole answer as `metadata`. Not set if it fails.
  - every page of `ListAliases` for this key: the list as `aliases`. Not set if it fails.
- A detail that fails leaves a message with `report_failure` and nothing else. The run makes the gap from it. The key stays.
- If the list itself fails with an error that the base raises: the gap of `ListKeys` with the Region, a message, and an empty `IncompleteList`.
- `async get_key_rotation_status(region, key_id)`: the answer of `GetKeyRotationStatus`, or `None` and a message.

**`Grants(facade, region, key_id)`** has the attributes `region` and `key_id`. `_parse_grant(raw_grant)` returns the grant ID and a mapping:

| Name | From |
|---|---|
| `key_id`, `grant_id`, `name`, `create_date` | `KeyId`, `GrantId`, `Name`, `CreationDate` |
| `grantee_principal`, `retiring_principal`, `issuing_account` | `GranteePrincipal`, `RetiringPrincipal`, `IssuingAccount`, unchanged |
| `operations`, `constraints` | `Operations`, `Constraints` |
| `arn` | `format_arn` with the partition of the facade, `kms`, the Region, the account from `account_of` and `grant/ID`; `None` without an account |

**`Keys(facade, region)`** is an `AWSCompositeResources` with the child `(Grants, 'grants')`.

- `_parse_key(raw_key)`, async: the key ID, and `described(raw_key)` after `add_rotation(key, self.facade.kms, self.region)`, plus `aliases`: one mapping for each alias that has `AliasArn` and `AliasName`, with `id`
  (`get_non_provider_id` of the ARN), `name` (without the leading `alias/`), `arn` and `key_id` (`TargetKeyId`).
- `fetch_all()`: every key under its ID, then the grants of each key, then `grants_collection_status` of each key: the entry `(Region, key ID)` of `facade.kms.grants_collection_status`, or `unknown` if the
  facade has no such mapping or entry.
