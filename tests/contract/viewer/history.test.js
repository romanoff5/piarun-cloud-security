'use strict'
const assert = require('node:assert/strict')
const {test} = require('node:test')

require('../../../piarun/report/viewer/js/scan_history.js')
const history = globalThis.ScoutScanHistory
const item = 'ec2.regions.eu-west-1.volumes.vol-a'

function documentOf(schema, finding) {
    const data = {provider_code: 'aws', account_id: '111111111111', services: {ec2: {findings: {'fixture-rule': finding}}}}
    if (schema === 1) {
        data.report_schema_version = 1
        data.collection_status = {complete: true}
    }
    return data
}

test('a schema 0 assignment and portable JSON have equal historical counts', () => {
    const text = JSON.stringify(documentOf(0, {items: [item], flagged_items: 1}))
    const scan = history.inspect(history.decode('scoutsuite_results =\n' + text), 'JavaScript result')
    const portable = history.inspect(history.decode(text), 'SQLite result exported for history')
    const comparison = history.compare(scan, portable)
    assert.equal(comparison.rows[0].before, 1)
    assert.equal(comparison.rows[0].after, 1)
    assert.equal(comparison.rows[0].valid, false)
    assert.equal(comparison.resolved, 0)
})

test('an exception in the next report is not shown as a resolved finding', () => {
    const earlier = history.inspect(documentOf(1, {items: [item], flagged_items: 1, assessment_status: 'flagged'}), 'Earlier')
    const exception = {items: [], excepted_items: [item], flagged_items: 0, assessment_status: 'excepted'}
    const later = history.inspect(documentOf(1, exception), 'Later')
    const comparison = history.compare(earlier, later)
    assert.equal(comparison.rows[0].valid, true)
    assert.deepEqual(comparison.rows[0].resolvedIds, [])
    assert.equal(comparison.resolved, 0)
})

test('a different list position cannot establish that an excepted item was resolved', () => {
    const path = item + '.entries.'
    const before = {items: [path + '0'], flagged_items: 1, assessment_status: 'flagged'}
    const after = {items: [], excepted_items: [path + '1'], flagged_items: 0, assessment_status: 'excepted'}
    const earlier = history.inspect(documentOf(1, before), 'Earlier')
    const later = history.inspect(documentOf(1, after), 'Later')
    const comparison = history.compare(earlier, later)
    assert.equal(comparison.rows[0].before, 1)
    assert.equal(comparison.rows[0].after, 0)
    assert.equal(comparison.rows[0].valid, false)
    assert.equal(comparison.resolved, 0)
})
