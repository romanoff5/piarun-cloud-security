'use strict'
const assert = require('node:assert/strict')
const {test} = require('node:test')
const {load, plain} = require('./load.js')

const viewer = load(['dom', 'results', 'csv', 'resource_files', 'finding_items', 'finding_files'])
const queue = (name, fields) => ({path: `services.sqs.regions.eu-west-1.queues.${name}.view`, places: new Map([['regions', 'eu-west-1']]), fields})
const row = (path, kind = 'flagged') => ({path, kind, cards: [], observations: []})
/** entries: [row, match]. The groups have another order than the rows, as on a page with several types. */
function file(entries, format, rule = 'queue-open') {
    const groups = new Map([['any type', entries.map(([row, match]) => ({row, match})).reverse()]])
    return viewer.findingData.findingFile(rule, entries.map(([row]) => row), groups)?.(format)
}

test('a row for each flagged item in the order of the finding, with the fields of its resource', () => {
    const entries = [[row('sqs.a.policy'), {resource: queue('a', {name: 'a', open: false})}], [row('sqs.c', 'secure'), {resource: queue('c', {name: 'c'})}],
        [row('sqs.b.policy'), {resource: queue('b', {name: 'b', count: 0})}]]
    const {name, text} = file(entries, 'csv')
    assert.equal(name, 'queue-open.csv')
    assert.equal(text, 'Item,Region,name,open,count\nsqs.a.policy,eu-west-1,a,false,\nsqs.b.policy,eu-west-1,b,,0\n')
    assert.deepEqual(JSON.parse(file(entries, 'json').text)[1], {Item: 'sqs.b.policy', Region: 'eu-west-1', name: 'b', count: 0})
})

test('an item without a resource keeps its row, and a resource that was not read says so', () => {
    const rows = JSON.parse(file([[row('guardduty.regions.eu-west-1'), {}], [row('sqs.a'), {error: new Error('Refused')}],
        [row('sqs.b'), {ambiguous: true, error: undefined}]], 'json').text)
    assert.deepEqual(rows, [{Item: 'guardduty.regions.eu-west-1'}, {Item: 'sqs.a', 'Not read': 'The resource could not be read: Refused'},
        {Item: 'sqs.b', 'Not read': 'More than one resource fits this item.'}])
})

test('two items of one resource are two rows, and a field called Item is not replaced', () => {
    const resource = queue('a', {Item: 'own'})
    const rows = JSON.parse(file([[row('sqs.a.one'), {resource}], [row('sqs.a.two'), {resource}]], 'json').text)
    assert.deepEqual(rows.map(Object.values), [['sqs.a.one', 'eu-west-1', 'own'], ['sqs.a.two', 'eu-west-1', 'own']])
})

test('hostile values are neither a formula nor part of a folder', () => {
    const {name, text} = file([[row('=cmd()'), {resource: queue('a', {name: '@SUM(1)'})}]], 'csv', '../rule')
    assert.equal(name, '.._rule.csv')
    assert.match(text, /\n'=cmd\(\),eu-west-1,'@SUM\(1\)\n$/)
})

test('a finding that flags nothing has no file', () => {
    assert.equal(file([[row('sqs.a', 'secure'), {resource: queue('a', {})}]], 'csv'), undefined)
})
