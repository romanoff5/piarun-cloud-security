# Guide for rule texts and conditions

For whoever writes an AWS rule in PCI-06. You need only this guide, the requirement of the rule, [RULE-FORMAT.md](../RULE-FORMAT.md), [GLOSSARY.md](../../../GLOSSARY.md) and the public source that the requirement names.

**Do not open** an existing rule of this product or of Scout Suite, their history, an old report or another copy of the repository. If you remember a text of Scout Suite, do not use it. If something is missing in the requirement, ask; do not look it up in the product.

## What you write

| Field | What it says | Size |
|---|---|---|
| `description` | The title: the state that was found, as a phrase and not as a sentence | Up to 80 characters |
| `rationale` | What can happen because of this state, and what the rule does not know | 2 or 3 sentences |
| `remediation` | What to change, where, and what to check before | 1 to 4 sentences. Only if the requirement asks for it |
| `references` | Every source that the requirement names, and at most two more pages that help with the change | `https://docs.aws.amazon.com/`, `nist.gov` |
| `conditions` | The requirement in the words of the rule format | As few questions as possible |

All other fields are given and stay as they are.

## Title

- Name the resource and its state: "SNS Topic Without Encryption at Rest". Capitals as in a heading.
- Say what was seen, not what could happen, and not what to do.
- Arguments: the requirement says which ones there are and what they mean. The title must read well with each value: `Queue Policy With _ARG_0_ for Everyone`.
- Two rules must not have the same title.

## Rationale

1. **Who can do what** because of this state. A concrete person or event, not "security risks".
2. **What else is needed** for damage, if the level is "warning". A "review" says that the state can be wanted, and what the reader has to decide.
3. **What the rule does not see**, if the requirement names a limit.

The requirement names a reason for the level:

| Reason | Meaning |
|---|---|
| `D-OPEN`, `D-TAKE`, `D-LEAK` | Everyone can reach or use it; it gives control of an identity or the account; data or credentials can be read by others |
| `D-BLIND`, `D-LOSS`, `D-FLAW` | Nobody can see what happened; something is lost for good; a known fault in software stays open |
| `W-LAYER`, `W-WATCH`, `W-RECOVER` | One protection is missing; a log or alarm is missing; an outage or deletion costs more |
| `W-LEFT`, `W-BROAD` | Something unused or outdated is there; more is allowed than most need |
| `R-INTENT`, `R-PATH` | It can be wanted; it is a possible path that nobody has proven |

A "danger" can still have a limit that the rule does not see. Name it at the end.

## Remediation

- Name the setting as the console or the API calls it. No complete commands.
- Say first what can break: an application that still uses the old way, costs, a restart, or that it cannot be undone.
- Nothing that the scanner would have to do. It only reads.

## Claims

| Write | Not |
|---|---|
| What the condition proves: "The policy allows ..." | "Attackers have accessed ..." |
| "can", if a second fault is needed | "will", "always", "critical" |
| "no filter with the expected pattern was found" | "nobody is told", if the rule looks at filters only |
| A number only if the source has it | Invented costs, times or probabilities |

No claim of compliance with a benchmark, and no text, title or order of one. Control numbers are given and not yours to write.

## Language

- Plain English, short sentences, present tense. Words from the glossary: "level" and not "severity", "resource" and not "asset".
- AWS names as AWS writes them: Amazon S3, AWS KMS, security group.
- Your own words, also compared with the requirement: do not repeat its sentences. **Take facts and names from the source, and no sentence and no half sentence.** Six words in a row that are also in the source or in Scout Suite come back to you.
- No idioms, no fear, no advertising, no exclamation marks.

## Form

- `rationale` and `remediation` may use `<code>`, `<b>`, `<br>`, `<ul>` and `<li>`. Nothing else, no links, no attributes. Write `&lt;` for `<`. The report shows any other tag as text, except `<ol>` and `<samp>` of older texts.
- Names of fields, values and actions stand in `<code>`.
- The title is plain text.
- JSON in UTF-8 with four spaces.

## Conditions

1. Start from the table in the requirement: which values are insecure, which are secure, and when nobody can tell.
2. Use the operator that says exactly this. A missing value has to be **unknown** if the requirement says so: `false` does that, `notTrue` too, `notEqual` does not.
3. Do not ask again for what the path already says, and do not ask twice.
4. Do not add an exception that the requirement does not have. If you think that one is missing, say so.
5. Use the shared conditions that the requirement names, with `_INCLUDE_`.
6. A path that ends in `id` gives the name of the entry, such as `ingress`.
7. `withKey` asks whether an entry is there, also one without a value. `notNull` asks whether it has a value. The requirement says which one is meant. If it does not, ask.
8. A path to another service cannot use `id` for "the one of this item": it would mean all entries, and the outcome is unknown. Ask for the name with `_GET_VALUE_AT_`. For a path of the item that ends in `id`, it gives the name of that object.
9. `containAtLeastOneOf` and `containNoneOf` look at a text or at the elements of a list. An object counts as one element that equals no expected text, and its names are not looked at. `withKey` does look at them.

## Before you hand it over

- [ ] The title is true for every item that the condition flags, and for each argument.
- [ ] The rationale fits the level: "danger" needs no second fault, "review" names the decision.
- [ ] A reader who does not know the service knows where to click after the remediation.
- [ ] Every fact is in one of the references.
- [ ] Nothing says more than the condition proves.
- [ ] No sentence comes from the source.

## Example

Requirement: a file share `shares.id` with the field `audit` (Boolean). Insecure: `false`. Unknown: no value. Level "warning", `W-WATCH`. This service does not exist.

```json
{
    "description": "File Share Without an Access Log",
    "rationale": "Nobody can find out later who opened or changed a file on this share. Files are not open to others because of it, but a theft would leave no trace here. Logs of the network can still show part of it.",
    "remediation": "Turn on <code>audit</code> for the share. Before, choose where the log is kept and for how long, because it grows with every access.",
    "references": ["https://docs.example/shares/audit"],
    "conditions": ["and", ["audit", "false", ""]]
}
```
