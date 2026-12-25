# P6-E: API Gateway

New AWS service `apigateway`: REST, HTTP and WebSocket APIs, their stages and routes, and custom domain names. It is part of the
default scan. Before this change an API that anyone could call left no trace in the report.

## Collection

| SDK call | Stored | Not stored |
|---|---|---|
| `apigateway:GetRestApis`, `apigatewayv2:GetApis` | ID, name, ARN, endpoint types, VPC endpoints, resource policy, CORS, default endpoint, TLS policy, tags, AWS warnings | Binary media types, compression size, import details (no security meaning) |
| `GetStages` (both) | Access log target and format, log levels, data tracing, cache and its encryption, throttling, web ACL, client certificate ID, X-Ray, tags, **names** of stage variables | **Values of stage variables**, because they can hold secrets; canary settings, documentation version |
| `apigateway:GetResources` with `embed=methods`, `apigatewayv2:GetRoutes` | Route, authorization type, authorizer ID, scopes, API key flag | Integrations, request models and parameters (backend details that can hold credentials) |
| `apigateway:GetDomainNames` | Name, ARN, status, endpoint types, TLS policy, certificate ARNs, mutual TLS truststore, target, tags | Certificate upload date, hosted zone IDs |

API keys, client certificates and integrations are never requested. Every list is read to the last page. A failed read is
recorded as a collection gap of `apigateway` in that Region, and the API keeps `routes_status` or `stages_status` = `failed`.

## Permission

One new IAM action, `apigateway:GET`. It is the only read action of the service and also covers API key values, so the published
policy limits it to the paths of APIs, resources, routes, stages and domain names. **A role that uses the previous policy files
gets a collection gap for this service until it is updated.** AWS managed policies such as `SecurityAudit` may differ.

## Rules

All six are on in `default` and `detailed`.

| Rule | Level | Flagged when | Unknown when |
|---|---|---|---|
| `apigateway-api-without-authorization` | warning | A deployed, non-private API has a route with authorization `NONE` and no resource policy that limits callers | Routes could not be read, or the policy could not be parsed |
| `apigateway-stage-without-logging` | warning | Neither access nor execution logs | Field missing |
| `apigateway-stage-without-waf` | review | REST stage of a non-private API without a web ACL | Field missing |
| `apigateway-stage-cache-unencrypted` | warning | A method caches responses without encryption | Field missing |
| `apigateway-stage-data-tracing` | warning | Full requests and responses are logged | Field missing |
| `apigateway-domain-weak-tls` | warning | The domain accepts TLS 1.0 | The TLS policy name is not known |

## Limits

- Backends that authenticate callers themselves, and a CDN or WAF in front of the API, are not visible.
- A conditional Deny counts as limiting callers only if just fixed networks, organizations or accounts are left (since 2026-12-25). A condition of an Allow is not judged: it always counts as a limit.
- Authorizers are identified but not examined.
- Not run against a live account.

Rollback: revert the commit. Older reports have no `apigateway` section and still open.
