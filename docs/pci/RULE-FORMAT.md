# Rule files

What a rule file, a ruleset and a condition mean. [Ticket 89](../../.scratch/pci-01r/issues/89-meaning-of-rule-files.md), [plan for PCI-04](../../.scratch/pci-04/spec.md),
[charter](../../.scratch/pci-programme/spec.md). Users write such files, so the format is an [external contract](EXTERNAL-CONTRACTS.md).

This document is enough to implement an engine without seeing the inherited one. The cases in [`operator_cases.py`](../../tests/contract/operator_cases.py) and
[`rule_file_cases.py`](../../tests/contract/rule_file_cases.py) decide where words are not exact. Where the inherited engine, which ticket 100 removed, answered differently, the case says so and names the entry in the list of
[disagreements](PCI-02/DISAGREEMENTS.md).

**Sources:** the 769 rule files, 13 condition files, 5 filters and 28 rulesets of the seven providers; results of synthetic scans; the [decision](../adr/0003-outcomes-are-derived-and-unknown-is-one.md)
that unknown is an outcome; the public documentation named below. The author had read the inherited engine before.

## Rule file

One JSON object. Its name without `.json` is the rule ID, unless `key` gives another.

| Field | Meaning |
|---|---|
| `description`, `rationale`, `remediation` | Title, reason, and what to do. Text; the last two may contain simple HTML |
| `dashboard_name` | What the checked objects are called, for example "Trails" |
| `path` | Which objects are checked, see [paths](#paths) |
| `conditions` | When an object is insecure, see [conditions](#conditions) |
| `key` | Rule ID made from arguments: `s3-bucket-world-_ARG_0_-policy` |
| `arg_names` | Names of the arguments for people |
| `id_suffix` | Added to the path of an insecure or unknown item, so that the report marks this setting |
| `class_suffix` | Name of the setting to mark, if it is not the last part of the item |
| `display_path` | Which object the report shows for an item. Does not change the item |
| `keys` | Paths of the values that a list of items shows |
| `references`, `compliance` | Addresses; entries with `name`, `version` and `reference` of a benchmark |
| `evidence_policy`, `evidence` | How the proof of a finding is made. `evidence` names the `resource`, the `fields` with their type or permitted values, and in `applies` when it applies. Own addition of this product, described in [rule evidence](../modernization/RULE_EVIDENCE.md) |
| `finding_category`, `policy_requirement` | Marks a rule that depends on a requirement of the organization, and which one |

Required: `description`, `dashboard_name`, `path`, `conditions`.

## From a rule to a finding

1. Every object at `path` is one item. Its name is the path with real names: `s3.buckets.logs`.
2. Conditions met: **insecure**. Not met: **secure**. Not decidable: **unknown**.
3. No object at `path`: nothing to evaluate. If `path` itself does not exist in the results, that is a gap, and the finding is incomplete (X-30).
4. An error in a rule is an unknown item. It ends neither this rule nor another.

## Paths

Names joined by `.`. The first is the service.

| Part | Meaning |
|---|---|
| `id` | Every entry of an object, or every element of a list. The name of an element is its position, from 0 |
| A name | This entry |
| `.` at the end | The object itself: `s3.buckets.id.` |
| `this` | The item. `this.name` is a field of it |

- In a condition, a path that begins like the path of the rule means **the same** objects: with the rule path `svc.racks.id.units.id`, the condition path `svc.racks.id.up` asks the rack of this unit.
- A path that begins with a service but goes elsewhere asks another place of the results.
- Any other path starts at the item: `on` is the field `on` of the item.
- A path that leads nowhere gives no value.

## Conditions

`[path, operator, expected value]`, or a group: `["and", ...]`, `["or", ...]`, `["not", condition]`. Groups can contain groups. An empty list is always met.

| Group | Met | Not met | Otherwise |
|---|---|---|---|
| `and` | All parts are met | One part is not met, also if others are unknown | Unknown |
| `or` | One part is met, also if others are unknown | No part is met | Unknown |
| `not` | The part is not met | The part is met | Unknown |

### Rules for all operators

- **No value** (absent or `null`) is unknown. There are two exceptions. Operators that ask for absence give an answer. Operators that say "not" about a value are met, so that the item is reported and does not
  look clean: `notEqual`, `notContainString`, `notMatch`, `containNoneOf`, `notEmpty`.
- **A value of another type** than the operator can use is unknown. A Boolean is no number.
- **Text of a value:** numbers as decimal, Booleans as `True` and `False`, lists and objects in Python notation with single quotes: `[{'Type': 'redirect'}]`. Rule files compare with such texts.
- Expected values are texts or lists. A single text where a list is expected is a list with one element, and so is a single value of the results.
- Upper and lower case matter, unless a line says otherwise.
- An operator that nobody knows is unknown and gives a message with the name of the rule file.

### Values

| Operator | Met if |
|---|---|
| `equal`, `notEqual` | The text of the value is the expected text, or is not. The expected text `None` asks for absence |
| `true`, `false` | The value is this Boolean, or a text `true` or `false` in any case. Other values are unknown |
| `notTrue` | As `false` |
| `null`, `notNull` | There is no value or the text `None`; or there is one. Always an answer |
| `empty`, `notEmpty` | A list or object without entries, or a list that holds only `null`; or anything else. For `empty`, no value is unknown (X-27) |

### Numbers and length

| Operator | Met if |
|---|---|
| `lessThan`, `lessOrEqual`, `moreThan`, `moreOrEqual` | The value is a number, or a text with a number, and is below, at most, above or at least the expected one |
| `lengthLessThan`, `lengthMoreThan`, `lengthEqual` | The same for the number of entries of a list or object, or of characters of a text |

### Texts, lists and keys

| Operator | Met if |
|---|---|
| `containString`, `notContainString` | The text of the value contains the expected text, or does not |
| `match`, `notMatch` | The text of the value **begins** with a match for the regular expression, or for one of several; or does not. [Syntax](https://docs.python.org/3/library/re.html) of Python; `.` does not match a line break |
| `matchInList`, `containAtLeastOneMatching` | The same for at least one element of a list. A single text is a list with one element |
| `containAtLeastOneOf`, `containNoneOf` | At least one element is among the expected ones, or none is. An object counts as one element, and the names inside of it are not looked at |
| `containAtLeastOneDifferentFrom` | At least one element is not among the expected ones. Empty elements do not count |
| `withKey`, `withoutKey` | The object has an entry with this name, or a list has this element; or does not. A text has no entries |
| `withKeyCaseInsensitive`, `withoutKeyCaseInsensitive` | The same without regard to case |

### Dates

ISO 8601, with or without a time. Without a time zone it is UTC. A text that is no date, and a number, are unknown.

| Operator | Met if |
|---|---|
| `olderThan`, `newerThan` | More, or not more, time has passed than expected: `["90", "days"]`. Units: `days`, `hours`, `minutes`, `seconds` (X-28); others are unknown |
| `priorToDate` | The date is before the expected one. `08/05/2014` is 5 August 2014 |

### Addresses and ports

Ranges as in [RFC 4632](https://www.rfc-editor.org/rfc/rfc4632) and [RFC 4291](https://www.rfc-editor.org/rfc/rfc4291). A single address is a range of one. A text that is no range is unknown.

| Operator | Met if |
|---|---|
| `inSubnets`, `notInSubnets` | The whole range lies in one of the expected ranges, or does not. Ranges of IPv4 and IPv6 never contain each other |
| `isSubnetRange` | The range has more than one address |
| `isPrivateSubnet`, `isPublicSubnet` | The whole range is private in the [IANA registry](https://www.iana.org/assignments/iana-ipv4-special-registry/), or not. `0.0.0.0/0` is public |
| `openToEveryoneWith` | The expected range is needed by a group of the listed ranges that together is all of IPv4 or all of IPv6. A range inside of another listed one is not needed. The value is a list of objects with `CIDR` or `CIDRIP` |
| `portsInPortList` | One of the expected ports is in the value: a port, a range `400-500`, or a list of both |

### Policies and accounts

A value is a statement of an [IAM policy](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements.html) or its principal: a text, a list, or an object
whose `AWS` holds one or several.

| Operator | Met if |
|---|---|
| `containAction`, `notContainAction` | The statement covers the expected action, or does not. `*` and `?` are [wildcards](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_action.html) (X-26), case does not matter, `NotAction` covers everything else. An expected action with a wildcard means many, and one of them is enough. If both sides have wildcards and overlap only in part, such as `s3:*Object` and `s3:List*`, the actions that AWS has decide, for services in the [table of actions](PCI-06/ACTION-TABLE.md) (X-99). `Effect` is a question of its own |
| `containAtLeastOneAction` | It covers one of several actions |
| `containEveryAction` | It covers all actions that the expected one means, such as `s3:*`: one pattern of `Action` does so alone, or `NotAction` names none of them. Patterns that do so only together do not count. A pattern that fits every action of the table does so, such as `s3:?*` |
| `containActionBesides` | It covers an action that the first expected pattern means and none of the others does. `["s3:*", "s3:Get*"]`: something of Amazon S3 that does not begin with `Get`. A name or pattern that fits no action of AWS counts too, because AWS may add one; `s3:G*` fits actions with `Get` only and does not count. `NotAction` leaves such actions open, unless one of its patterns names everything that the first one means |
| `isCrossAccount`, `isSameAccount` | At least one principal does not belong to the expected account, or at least one does. `*` belongs to no account |
| `isAccountRoot` | The principal is the expected account as a whole, by its number or as `root` |
| `allowsEveryone` | The principal is everyone, and no condition limits who it is. A limit is a fixed value of a key that names the caller or its network. A wildcard may follow a fixed account or organization; with `ArnEquals` and `ArnLike`, it may also stand for the Region before the account. A condition such as `aws:SecureTransport` limits nobody |

| `allowsEveryRequest` | For policies without a principal: no condition limits which requests of the identity the statement allows. A limit is a positive comparison with a key that only some requests have, such as `iam:PassedToService`, `aws:CalledVia` or `kms:ViaService`, or with an ARN other than that of the caller. A value of wildcards only is none. Keys that say who the caller is, such as `aws:PrincipalOrgID` or `aws:PrincipalArn`, limit nothing, and neither do operators with `IfExists` |

A statement without what the operator asks for is unknown.

## Macros

| Macro | Where | Becomes |
|---|---|---|
| `_ARG_0_`, `_ARG_1_`, ... | Everywhere in a rule file, also inside a word | The argument of the ruleset entry |
| `_STRIPDOTS_(text)` | `key` | The text without dots |
| `_GET_VALUE_AT_(path)` | Paths, expected values, `id_suffix`; can be nested | The value at this path, for the same item |
| `_ACCOUNT_ID_` | Expected values | The number of the assessed account |
| `_IP_RANGES_FROM_FILE_(file, [])` | Expected values | The ranges of a file that comes with the product, or that a user gave with an option (`ip-ranges-from-args`) |
| `_INCLUDE_(conditions/file.json)` | First part of a condition | The conditions of this file. The second part lists names, the third what replaces them: `["_STATEMENT_"]`, `["s3.buckets.id.policy.Statement.id"]` |
| `_LIST_(name, ...)` | Arguments in rulesets | Placeholder in entries that are not enabled: a user writes the own list there |

An included file belongs to the same provider. A path never leaves the folder of the rules.

## Ruleset

| Field | Meaning |
|---|---|
| `about` | What the ruleset is for |
| `rules` | For each rule file a list of entries. Several entries evaluate the file several times, with other arguments. Each needs its own ID |
| `schema_version`, `profile_id`, `profile_version`, `policy_thresholds`, `source_default_ruleset`, `sources`, `benchmark`, `control_mappings` | Description of a [policy profile](../../GLOSSARY.md). No influence on the evaluation |

| Entry | Meaning |
|---|---|
| `enabled` | `false`: no finding |
| `level` | `danger`, `warning` or `review` |
| `args` | Texts or lists for `_ARG_0_` and so on. A list stays one where the argument is the whole text. One that is missing becomes empty |
| `comment`, `scored`, `score`, `versions` | Notes. No influence |

Anything that cannot be read or found, such as a rule file, an included file or a field outside of `rules`, gives a message, and the report shows that this rule was not evaluated (X-25, X-30).

## Questions to check the document

A reader who has not seen the inherited engine answers these from the text above: ticket 92 starts with them.

1. A bucket has no field `versioning`. The rule says `["versioning", "false", ""]`. Which outcome?
2. The same with `["versioning", "notEqual", "Enabled"]`?
3. `["and", A, B]`: A is unknown, B is not met?
4. `["not", A]`: A is unknown?
5. A rule has the path `svc.rows.id`, and `rows` is a list. How is the second element named?
6. `match` with `ab` and the value `xab`?
7. A principal is `*`. Is `isCrossAccount` met?
8. A list of ranges has `0.0.0.0/1` and `10.0.0.0/8`. Is `openToEveryoneWith` met for `0.0.0.0/1`?
9. A ruleset has two entries for one rule file, with other arguments, and the rule has no `key`. What must happen?
10. The path of a rule leads to an empty object. Is the finding incomplete?

Answers: 1 unknown. 2 met. 3 not met. 4 unknown. 5 `svc.rows.1`. 6 not met. 7 yes. 8 no. 9 a message, because both would have the same ID. 10 no, there is nothing to evaluate.
