# Ticket 119: a security group can have any name

Start from your own files, as they are now in the product: `given/119/`. Write the results to `out/119/`, with a short `NOTES.md`. This is a small change: titles, texts, references, conditions and all other fields stay as they are, unless you find something wrong; then say so in the notes and do not change it.

## Both files: `ec2-default-security-group-in-use.json` and `ec2-unused-security-group.json` (X-119)

The type `string` in `evidence.fields` takes the texts `unknown`, `failed`, `denied`, `partial`, `unavailable` and `n/a`, in any case, for "could not be read". The field `name` of a security group is chosen by the customer, so each of these can be a real name. A test with the engine of the product showed it: such a group is reported with an incomplete proof.

The engine has a new type for this, `text`: every text that is not empty was read. No value, null, an empty text or something that is no text was not read. The proof of `name` has to use it.

| `name` | Other fields of the proof | `ec2-unused-security-group`, nothing uses the group | `ec2-default-security-group-in-use`, the group is not the default one |
|---|---|---|---|
| `unknown`, `Failed`, `n/a`, `web` | read | flagged, complete | not flagged, complete |
| no value, null, empty | read | incomplete | incomplete |
| any | one was not read | incomplete | incomplete |

`string` stays right for a value that AWS or a collector sets.
