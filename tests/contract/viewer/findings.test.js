'use strict'
const assert = require('node:assert/strict')
const {test} = require('node:test')
const {load, plain} = require('./load.js')

const preview = name => '../../finding_viewer/js/' + name
const view = load(['results', preview('finding_items'), preview('finding_model')])
const scope = 'sqs.regions.eu-central-1.queues.queue-a'
const other = 'sns.regions.eu-central-1.topics.topic-a'
const bucket = 'ec2.regions.eu-central-1.instances.i-example'
const identity = 'k1:11111111111111111111111111111111'

function document(findings, collection = {complete: true, status: 'success', issues: []}) {
    return {report_schema_version: 1, provider_code: 'aws', collection_status: collection,
        services: {sqs: {findings}}}
}

function only(findings, collection) {
    return view.findingModels(document({fixture: findings}, collection), 'sqs')[0]
}

test('finding addresses retain dotted rule IDs and leave display filters with the existing driver', () => {
    assert.deepEqual(plain(view.findingAddress('services.sqs.findings')), {service: 'sqs', rule: null})
    assert.deepEqual(plain(view.findingAddress('services.sqs.findings.a.b.items')), {service: 'sqs', rule: 'a.b'})
    assert.equal(view.findingAddress('services.sqs.filters.queue.items'), null)
    assert.equal(view.findingAddress('services.sqs.regions.eu-central-1.queues'), null)
})

test('a finding keeps distinct outcomes, saved item keys and all recorded resource types', () => {
    const observations = [
        {resource_path: scope, outcome: 'insecure', observed_attributes: {encrypted: false, count: 0}},
        {resource_path: other, outcome: 'unknown', reason_codes: ['AccessDenied']},
        {resource_path: bucket, outcome: 'secure', observed_attributes: {encrypted: true}},
        {resource_path: scope + '.attributes.none', outcome: 'not_applicable'},
    ]
    const counts = {insecure: 1, unknown: 1, secure: 1, not_applicable: 1}
    const model = only({description: 'Mixed evidence', level: 'danger', assessment_status: 'incomplete',
        checked_items: 4, flagged_items: 1, items: [scope], item_keys: [identity],
        evaluation_summary: {counts, observations}},
    {complete: false, status: 'partial', issues: [{scope: 'sqs', status: 'denied', reason_code: 'AccessDenied'}]})
    assert.equal(model.status, 'incomplete')
    assert.deepEqual(plain(model.counts), counts)
    assert.deepEqual(plain(model.rows.map(row => [row.path, row.outcome]).sort()), [
        [bucket, 'secure'], [other, 'unknown'], [scope, 'insecure'], [scope + '.attributes.none', 'not_applicable'],
    ])
    assert.equal(model.rows.find(row => row.path === scope).key, identity)
    assert.equal(model.gaps.length, 1)
})

test('a recorded exception remains actionable and does not become a secure or flagged item', () => {
    const model = only({description: 'Accepted item', level: 'warning', assessment_status: 'evaluated',
        checked_items: 1, flagged_items: 0, items: [], excepted_items: [scope]})
    assert.equal(model.status, 'excepted')
    assert.deepEqual(plain(model.rows.map(row => [row.path, row.kind])), [[scope, 'excepted']])
})

test('zero on an earlier report and malformed evidence cannot establish a secure result', () => {
    const legacy = {services: {sqs: {findings: {old: {checked_items: 9, flagged_items: 0, items: []}}}}}
    assert.notEqual(view.findingModels(legacy, 'sqs')[0].status, 'secure')
    const malformed = only({assessment_status: 'evaluated', checked_items: 1, flagged_items: 0,
        evaluation_summary: {observations: [null, {resource_path: scope, outcome: 'unrecognised'}]}})
    assert.notEqual(malformed.status, 'secure')
})

test('search and status filters work together without obscuring incomplete findings by default', () => {
    const rows = view.findingModels(document({
        first: {description: 'Regional Encryption', level: 'danger', assessment_status: 'incomplete', items: [scope]},
        second: {description: 'Global encryption', level: 'warning', items: [other], flagged_items: 1},
        third: {description: 'Public exposure', level: 'warning', items: [bucket], flagged_items: 1},
    }), 'sqs')
    assert.equal(view.filterFindings(rows, {}).length, 3)
    assert.deepEqual(plain(view.filterFindings(rows, {query: 'ENCRYPTION', status: 'incomplete'}).map(row => row.rule)), ['first'])
})

test('resource lookups join raw and fully qualified item paths across types', async () => {
    const queueType = 'services.sqs.regions.id.queues'
    const topicType = 'services.sns.regions.id.topics'
    const resources = {[queueType]: scope, [topicType]: other}
    const calls = []
    const renderer = {
        pagesOf: () => Object.keys(resources).map(path => ({path})),
        resourceSource: (results, stored) => ({results, stored}),
        isDeclared: (provider, type) => provider === 'aws' && type === queueType,
        groupsOf: async (type, source) => {
            calls.push([type, source.stored])
            return [{resources: [{path: 'services.' + resources[type] + '.view', fields: {}}]}]
        },
    }
    const data = load(['finding_items', 'finding_resources'].map(preview), {Piarun: renderer}).findingData
    const rows = [scope + '.retention', 'services.' + other, ''].map(path => ({path, cards: [], observations: []}))
    const groups = await data.findingResourceGroups(rows, document({}), 'db')
    assert.deepEqual(calls, [[queueType, 'db'], [topicType, 'db']])
    assert.equal(groups.get(queueType)[0].match.setting, 'retention')
    assert.equal(groups.get(queueType)[0].match.declared, true)
    assert.equal(groups.get(topicType)[0].match.resource.path, 'services.' + other + '.view')
    assert.equal(groups.get(topicType)[0].match.declared, false)
    assert.equal(groups.get(undefined)[0].row.path, '')
})

test('unassessed service coverage cannot be promoted by a complete top-level collection flag', () => {
    const model = only({assessment_status: 'evaluated', checked_items: 1, flagged_items: 0, items: []},
        {complete: true, status: 'success', issues: [], coverage_matrix: {rows: [
            {service: 'sqs', status: 'NOT_ASSESSED', zero_findings_interpretation: 'NOT_VERIFIED_CLEAN'},
        ]}})
    assert.notEqual(model.status, 'secure')
})

test('same-path unknown cards do not become evidence for a flagged item', () => {
    const model = only({items: [scope], checked_items: 1, flagged_items: 1,
        finding_cards: [{resource_path: scope, outcome: 'UNKNOWN', detail: 'unread fixture'}]})
    assert.equal(model.rows.find(row => row.kind === 'flagged').cards.length, 0)
    const shown = [...model.cards, ...model.rows.flatMap(row => row.cards)]
    assert.ok(shown.some(card => card.detail === 'unread fixture'))
})

test('a saved resource root wins over a distinct resource whose dotted name looks like a checked field', async () => {
    const type = 'services.s3.buckets', root = 's3.buckets.finance', path = root + '.logging'
    const fixture = {path, cards: [{resource_path: root}], observations: []}
    const renderer = {
        pagesOf: () => [{path: type}],
        resourceSource: () => ({}),
        isDeclared: () => true,
        groupsOf: async () => [{resources: [root, path].map(name => ({path: 'services.' + name + '.view', fields: {}}))}],
    }
    const api = load(['finding_items', 'finding_resources'].map(preview), {Piarun: renderer}).findingData
    const found = (await api.findingResourceGroups([fixture], document({}), 'db')).get(type)[0].match
    assert.equal(found.resource.path, 'services.' + root + '.view')
    assert.equal(found.setting, 'logging')
    renderer.groupsOf = async () => { throw new Error('Rejected by report server') }
    const unread = (await api.findingResourceGroups([fixture], document({}), 'db')).get(type)[0].match
    assert.equal(unread.resource, undefined)
    assert.equal(unread.setting, 'logging')
    assert.match(unread.error.message, /Rejected/)
})

test('an UNKNOWN observation at the checked item path cannot silently choose a competing dotted resource', async () => {
    const type = 'services.s3.buckets', root = 's3.buckets.finance', path = root + '.logging'
    const row = {path, kind: 'unknown', cards: [], observations: [{resource_path: path, outcome: 'unknown'}]}
    const renderer = {
        pagesOf: () => [{path: type}],
        resourceSource: () => ({}),
        isDeclared: () => true,
        groupsOf: async () => [{resources: [
            {path: 'services.' + root + '.view', fields: {id: 'finance'}},
            {path: 'services.' + path + '.view', fields: {id: 'finance.logging'}},
        ]}],
    }
    const api = load(['finding_items', 'finding_resources'].map(preview), {Piarun: renderer}).findingData
    const candidates = await api.findingResourceGroups([row], document({}), 'db')
    const entry = [...candidates.values()][0][0]
    assert.equal(entry.row.path, path)
    assert.equal(entry.match.resource, undefined)
    row.observations[0].resource_identity = {resource_id: 'finance'}
    const identified = await api.findingResourceGroups([row], document({}), 'db')
    const match = [...identified.values()][0][0].match
    assert.equal(match.resource.path, 'services.' + root + '.view')
    assert.equal(match.setting, 'logging')
})
