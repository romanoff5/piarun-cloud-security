'use strict'
const assert = require('node:assert/strict')
const {test} = require('node:test')
const {load, plain} = require('./load.js')
const {results} = require('./sample.js')

const {readAddress} = load(['names', 'results', 'navigation_model', 'address'])
const read = (hash, scan = results()) => plain(readAddress(hash, scan))

test('no name is the dashboard', () => {
    for (const hash of ['', '#']) assert.deepEqual(read(hash), {kind: 'dashboard', path: '', service: null, title: 'Dashboard'})
})

for (const [hash, kind, service, title] of [
    ['#services.elbv2.findings', 'findings', 'elbv2', 'ELBV2 Dashboard'],
    ['#services.elbv2.findings.no-logs.items', 'items', 'elbv2', 'Load balancer without logs'],
    ['#services.elbv2.findings.a.b.items', 'items', 'elbv2', 'a.b'],
    ['#services.elbv2.filters.internal.items', 'items', 'elbv2', 'Internal load balancers'],
    ['#services.elbv2.regions.id.vpcs.id.lbs', 'resources', 'elbv2', 'ELBV2 Lbs'],
    ['#services.elbv2.regions.eu-central-1.vpcs.vpc-1.lbs', 'resources', 'elbv2', 'ELBV2 Lbs'],
    ['#services.elbv2.regions.eu-central-1.vpcs.vpc-1.lbs.web.view', 'resources', 'elbv2', 'ELBV2 Lbs'],
    ['#services.elbv2.regions.id.vpcs.id.lbs.id.listeners', 'resources', 'elbv2', 'ELBV2 Listeners'],
    ['#services.elbv2.regions', 'resources', 'elbv2', 'ELBV2 Regions'],
    ['#services.elbv2.external_attack_surface', 'resources', 'elbv2', 'ELBV2 External Attack Surface'],
    ['#service_groups.compute.summaries.external_attack_surface', 'resources', null, 'Compute External Attack Surface'],
    ['#services.elbv2.attack_paths_p5d', 'unlisted', 'elbv2', 'ELBV2 Attack Paths P5d'],
    ['#services.elbv2.a.b.view', 'unlisted', 'elbv2', 'ELBV2 View'],
    ['#services%2Eelbv2%2Efindings', 'findings', 'elbv2', 'ELBV2 Dashboard'],
]) {
    test(`${hash} is a page`, () => {
        const page = read(hash)
        assert.deepEqual([page.kind, page.service, page.title], [kind, service, title])
        assert.equal(page.path, decodeURIComponent(hash.slice(1)))
    })
}

test('a service that the scan did not read is not an empty page (W2)', () => {
    for (const hash of ['#services.iam.findings', '#services.iam.password_policy', '#services.iam.findings.any.items',
        '#services.iam.filters.any.items', '#services.iam.relationship_graph']) {
        assert.equal(read(hash).kind, 'unread', hash)
    }
    assert.equal(read('#services.iam.findings').title, 'IAM Dashboard')
})

test('what the report does not have is unknown (W2)', () => {
    for (const hash of ['#nonsense', '#services', '#services.', '#services..findings', '#services.nosuch.findings',
        '#services.elbv2.findings.nosuch.items', '#services.elbv2.filters.nosuch.items', '#services.elbv2.filters',
        '#services.awslambda.filters.internal.items', '#services.elbv2.findings.internal.items', '#services.nosuch.any', '#services.elbv2', '#services.constructor.findings',
        '#services.elbv2.findings.toString.items', '#services.__proto__.findings', '#%E0%A4%A', '#services.elbv2xfindings']) {
        assert.equal(read(hash).kind, 'unknown', hash)
    }
})

test('results without a list of pages still have findings', () => {
    assert.equal(read('#services.elbv2.findings', {...results(), metadata: {}}).kind, 'findings')
})
