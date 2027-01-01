'use strict'
const assert = require('node:assert/strict')
const {test} = require('node:test')
const {load, plain} = require('./load.js')
const {results} = require('./sample.js')

const viewer = load(['names', 'results', 'navigation_model', 'status', 'csv'])

test('names of services and types', () => {
    const {serviceName, words, summaryName} = viewer
    assert.deepEqual(['awslambda', 'bigquery', 'elbv2', 'constructor'].map(serviceName), ['Lambda', 'Bigquery', 'ELBV2', 'Constructor'])
    assert.deepEqual(['dns_domains', 'v_p_c', 'lbs', ''].map(words), ['Dns Domains', 'VPC', 'Lbs', ''])
    assert.deepEqual(['external attack surface', 'password_policy'].map(summaryName), ['External attack surface', 'Password Policy'])
})

test('the sidebar has each group, service and type that is not hidden', () => {
    const [compute, security] = plain(viewer.navigationOf(results()))
    assert.deepEqual([compute.name, security.name], ['Compute', 'Security'])
    assert.deepEqual(compute.summaries.map(({name}) => name), ['External attack surface'])
    assert.deepEqual(compute.services.map(({name}) => name), ['Lambda', 'ELBV2'])
    assert.deepEqual(compute.services[1].resources.map(({name, count}) => [name, count]), [['Dns Domains', 0], ['Lbs', 1], ['Regions', null]])
    assert.deepEqual(security.services[0].resources, [])
})

test('damaged lists of pages do not stop the report', () => {
    for (const metadata of [{}, {compute: null}, {compute: {ec2: null}}, {compute: {ec2: {resources: [], summaries: 'x'}}}]) {
        assert.ok(Array.isArray(viewer.navigationOf({metadata})) && Array.isArray(viewer.pagesOf({metadata})))
    }
})

test('results that the viewer can read, and those that it must refuse', () => {
    assert.equal(viewer.checkedResults(results()).report_schema_version, 1)
    const {report_schema_version: _, ...earlier} = results()
    assert.ok(viewer.checkedResults(earlier))
    for (const wrong of [undefined, null, [], 'x', {}, {...results(), report_schema_version: 2}, {...results(), report_schema_version: '1'},
        {...results(), services: null}, {...results(), last_run: undefined}]) {
        assert.throws(() => viewer.checkedResults(wrong), {name: 'Error'})
    }
})

const status = details => Object.values(plain(viewer.serviceStatus({incomplete_rules: 0, collection_issues: 0, ...details})))

test('each status of the scanner has its word and its look', () => {
    for (const [details, look, word] of [
        [{status: 'issues', max_level: 'danger'}, 'danger', 'Issues found'], [{status: 'issues', max_level: 'warning'}, 'warning', 'Issues found'],
        [{status: 'issues', max_level: 'danger', incomplete_rules: 1}, 'danger', 'Issues found (incomplete)'],
        [{status: 'issues', max_level: 'warning', collection_issues: 2}, 'warning', 'Issues found (incomplete)'],
        [{status: 'passed'}, 'good', 'Passed'], [{status: 'incomplete'}, 'incomplete', 'Incomplete'],
        [{status: 'review_required'}, 'review', 'Policy review required'], [{status: 'not_in_use'}, 'notused', 'Not in use'],
        [{status: 'not_assessed'}, 'unknown', 'Not assessed'], [{flagged_items: 1, max_level: 'danger'}, 'danger', 'Issues found'],
    ]) assert.deepEqual(status(details), [look, word])
})

test('nothing has passed that does not say so, or that has gaps', () => {
    for (const details of [{}, {flagged_items: 0, checked_items: 5}, {status: 'later_value'}, {status: null}, {status: 'constructor'},
        {status: 1}, {status: 'passed', incomplete_rules: 1}, {status: 'passed', collection_issues: 1}]) {
        const [look, word] = status(details)
        assert.ok(look === 'incomplete' && word !== 'Passed' && word.length > 0, JSON.stringify(details))
    }
})

test('CSV: quotes, line breaks, and names that a spreadsheet would run', () => {
    const text = viewer.csv([['a', 'b,c', 'say "x"', 'two\nlines'], ['=1+1', '+1', '-1', '@x'], ['\tx', '=a,"b"', -1, null], ['ä', 0, 'a=b', undefined]])
    assert.equal(text, 'a,"b,c","say ""x""","two\nlines"\n\'=1+1,\'+1,\'-1,\'@x\n\'\tx,"\'=a,""b""",-1,\nä,0,a=b,\n')
})
