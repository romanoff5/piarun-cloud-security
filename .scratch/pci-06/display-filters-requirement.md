# Ticket 117: two display filters that list too much or too little

Start from your own files, as they are now in the product: `given/117/`. Write the results to `out/117/`, with a short `NOTES.md`. A display filter makes no finding: it lists resources in the report.

## 1. `ec2-security-group-with-public-cidr-grant.json` (X-87)

You wrote it with two ranges that are too small, because that fault had to stay at the time. It is to be repaired now.

| | |
|---|---|
| Item | `this`: one network that a security group lets in. `path`, `display_path` and `dashboard_name` stay |
| Listed | The network does not lie as a whole in one of the three private ranges of [RFC 1918](https://www.rfc-editor.org/rfc/rfc1918), section 3 |
| Not listed | The whole network lies in one of them |
| Unknown | No network, or a text that is none |

| Network | Answer |
|---|---|
| `10.1.0.0/16`, `172.16.0.0/12`, `172.20.0.0/16`, `172.31.255.255/32`, `192.168.0.0/16`, `192.168.7.0/24` | not listed |
| `0.0.0.0/0`, `172.0.0.0/8`, `172.32.0.0/16`, `192.168.0.0/15`, `198.51.100.0/24`, `::/0` | listed |

Your shared condition `conditions/ip-not-in-private-space.json` (file 6 of ticket 108) asks exactly this. Use it if it fits, so that the ranges stand in one place. The description says "Some Private Ranges"; check whether it is still right.

## 2. `iam-role-for-service.json` (X-88)

| | |
|---|---|
| Item | One statement of the trust policy of a role. `path`, `display_path`, `dashboard_name` and `key` stay |
| Arguments | `_ARG_0_`: name of the service for the description, `EC2` or `Lambda`. `_ARG_1_`: its principal, a text or a list of texts |
| Listed | `Effect` is `Allow`, the statement covers `sts:AssumeRole`, `Principal` has an entry `Service`, and at least one service in it is one of `_ARG_1_` |
| Not listed | One of these is not so |
| Unknown | One has no value, and no other one decides |

`Service` can be a text or a list: <https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_principal.html>. You did the same for `iam-ec2-role-without-instances` in ticket 33.

| `Principal` | List "EC2" | List "Lambda" |
|---|---|---|
| `{"Service": "ec2.amazonaws.com"}` | listed | not listed |
| `{"Service": ["lambda.amazonaws.com", "ec2.amazonaws.com"]}` | listed | listed |
| `{"Service": "ec2.amazonaws.com.cn"}`, the name in the Regions of China | listed | not listed |
| `{"Service": ["ecs-tasks.amazonaws.com"]}`, `{"AWS": "*"}` | not listed | not listed |

Please give the two values of `args` for the ruleset, too, in `NOTES.md`. Today they are `["EC2", "ec2.amazonaws.com"]` and `["Lambda", "lambda.amazonaws.com"]`.
