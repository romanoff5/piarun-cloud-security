'use strict'
/* Small results with each kind of page. */

const resource = (path, count, more = {}) => ({cols: 2, path, ...(count === undefined ? {} : {count}), ...more})

const results = () => ({
    report_schema_version: 1,
    last_run: {summary: {}},
    metadata: {
        compute: {
            summaries: {'external attack surface': {cols: 1, path: 'service_groups.compute.summaries.external_attack_surface'}},
            awslambda: {resources: {functions: resource('services.awslambda.regions.id.functions', 2)}},
            elbv2: {
                summaries: {'external attack surface': {cols: 1, path: 'services.elbv2.external_attack_surface'}},
                resources: {
                    dns_domains: resource('services.elbv2.dns_domains', 0),
                    lbs: resource('services.elbv2.regions.id.vpcs.id.lbs', 1),
                    listeners: resource('services.elbv2.regions.id.vpcs.id.lbs.id.listeners', 3, {hidden: true}),
                    regions: resource('services.elbv2.regions'),
                },
            },
        },
        security: {
            iam: {summaries: {password_policy: {cols: 1, path: 'services.iam.password_policy'}}, resources: {}},
        },
    },
    services: {
        awslambda: {findings: {}},  // An earlier report has no filters.
        elbv2: {findings: {'no-logs': {description: 'Load balancer without logs', flagged_items: 1, level: 'warning'}, 'a.b': {}},
            filters: {internal: {description: 'Internal load balancers'}}},
    },
})

module.exports = {results}
