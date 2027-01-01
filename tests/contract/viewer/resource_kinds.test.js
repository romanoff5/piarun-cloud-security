'use strict'
const assert = require('node:assert/strict')
const {test} = require('node:test')
const {document, linksOf, textOf} = require('./fake_document.js')
const {load, plain} = require('./load.js')

const SCRIPTS = ['results', 'stored_results', 'dom', 'declarations', 'resource_data', 'resource_others', 'resource_values', 'resource_fields',
    'resource_tables', 'resource_sections']
const viewer = load(SCRIPTS, {document, encodeURI})
const USERS = 'services.iam.users', SUBNETS = 'services.vpc.regions.id.vpcs.id.subnets'
const results = {services: {iam: {users: {u1: {name: 'anna'}}}, vpc: {regions: {r: {vpcs: {v: {name: 'main', subnets: {s1: {name: 'left'}}}}}}}}}
const resource = {key: 'k', path: 'services.x.regions.r.vpcs.v.k.view', fields: {}, places: new Map([['regions', 'r'], ['vpcs', 'v']])}
const context = {rules: [], results, homes: new Map([['services.vpc.regions.r.vpcs.v', 'main']])}

const made = (fields, values, more = {}) => viewer.fieldLines(fields, values, resource, {...context, ...more})
const lines = (...all) => made(...all).map(textOf)
const line = (parts, values) => lines([{kind: 'line', label: 'X', parts}], values)[0]
const entries = (parts, list, more) => lines([{kind: 'each', path: 'a', parts, ...more}], {a: list})

test('words that are only there if there is a value', () => {
    const parts = [{kind: 'text', path: 'id'}, {kind: 'mark', path: 'writer', text: ' (writer)'}]
    assert.deepEqual([true, {}, 'yes'].map(writer => line(parts, {id: 1, writer})), Array(3).fill('X: 1 (writer)'))
    assert.deepEqual([false, null, undefined].map(writer => line(parts, {id: 1, writer})), Array(3).fill('X: 1'))
})

test('how many entries there are, or the number itself', () => {
    const count = value => line([{kind: 'count', path: 'a'}], {a: value})
    assert.deepEqual([[1, 2], {x: 1}, [], {}, 0, 7].map(count), ['X: 2', 'X: 1', 'X: 0', 'X: 0', 'X: 0', 'X: 7'])
    assert.deepEqual([null, undefined, 'odd'].map(count), ['X: None', 'X: Not in the results', 'X: odd'])
})

test('entries one after the other, with their names if they have some', () => {
    const all = value => line([{kind: 'entries', path: 'a'}], {a: value})
    assert.deepEqual([['x', 'y'], {n: 1, m: false}, [], 'odd'].map(all), ['X: x, y', 'X: n=1, m=false', 'X: (empty list)', 'X: odd'])
})

test('a link to what the name of an entry is the ID of', () => {
    const named = more => made([{kind: 'each', path: 'a', parts: [{kind: 'named', type: USERS, ...more}]}], {a: {u1: {own: 'Own'}, gone: {own: ''}}})
    assert.deepEqual(named({}).map(textOf), ['anna', 'gone'])
    assert.deepEqual(named({}).flatMap(linksOf), ['#services.iam.users.u1.view'])
    assert.deepEqual(named({name: 'own'}).map(textOf), ['Own', 'gone'])
})

test('an ID of a place that the resource does not name is no link', () => {
    const fields = [{kind: 'link', label: 'X', path: 'a', type: SUBNETS}]
    assert.deepEqual(made(fields, {a: 's1'}).flatMap(linksOf), ['#services.vpc.regions.r.vpcs.v.subnets.s1.view'])
    const inRegion = {...resource, places: new Map([['regions', 'r']])}
    const [[alone], [inside]] = [{key: 'f', path: 'services.x.regions.r.f.view'}, {key: 'v', path: 'services.vpc.regions.r.vpcs.v.view'}].map(
        where => viewer.fieldLines(fields, {a: 's1'}, {...inRegion, ...where}, context))
    assert.deepEqual([textOf(alone), linksOf(alone)], ['X: s1', []])
    assert.deepEqual([textOf(inside), linksOf(inside)], ['X: left', ['#services.vpc.regions.r.vpcs.v.subnets.s1.view']])
})

test('a place with the name of its resource', () => {
    const home = homes => textOf(viewer.fieldLines([{kind: 'home', label: 'VPC', path: 'vpcs', type: 'services.vpc.regions.id.vpcs'}], {}, resource, {...context, homes})[0])
    assert.equal(home(context.homes), 'VPC: v (main)')
    assert.equal(home(new Map()), 'VPC: v')
})

test('every value below an object on a line of its own, and a closed document', () => {
    assert.deepEqual(lines([{kind: 'flat', path: 'a'}], {a: {b: {c: 1}, d: [false]}}), ['b.c: 1', 'd.0: false'])
    assert.deepEqual(lines([{kind: 'flat', path: 'a'}], {}), ['Not in the results'])
    const document_ = {kind: 'document', label: 'Policy', path: 'a'}
    assert.match(lines([document_], {a: {Action: '<b>'}})[0], /^Policy Details\{ "Action": "<b>" \}$/)
    assert.deepEqual(lines([document_], {a: null}), ['Policy: None'])
})

test('entries without a path are those of the object itself', () => {
    const inner = {kind: 'each', parts: [{kind: 'name'}], fields: [{kind: 'text', label: 'size', path: 'size'}]}
    assert.deepEqual(lines([inner], {x: {size: 1}, y: {size: 0}}), ['xsize: 1', 'ysize: 0'])
    assert.deepEqual(entries([{kind: 'name'}, {kind: 'code', before: ': '}], {x: 1, y: null}), ['x: 1', 'y: None'])
})

test('conditions on several fields, and on the number of entries', () => {
    const note = more => lines([{kind: 'note', text: 'N', ...more}], {a: [1], b: {c: 1}, zero: 0}).length
    assert.deepEqual([{when: ['a', 'b.c']}, {when: ['a', 'zero']}, {when: 'a.0'}, {when: 'a.1'}, {when: 'a.length'}].map(note), [1, 0, 1, 0, 0])
    assert.deepEqual([{unless: ['a', 'zero']}, {unless: ['a', 'b']}].map(note), [1, 0])
})

test('a moment as text, in seconds and in milliseconds', () => {
    const moment = value => lines([{kind: 'date', label: 'X', path: 'a'}], {a: value})[0].slice(3)
    const noon = new Date(Date.UTC(2027, 0, 1, 12)).toString()
    assert.deepEqual(['2027-01-01 12:00:00+00:00', '2027-01-01T12:00:00.000+0000', 1798804800, 1798804800000].map(moment), Array(4).fill(noon))
    assert.deepEqual(['soon', '', null, true].map(moment), ['soon', '(empty)', 'None', 'true'])
})

test('a page about one object', async () => {
    const source = viewer.resourceSource({services: {iam: {password_policy: {a: 1}, other: null}}}, 'js')
    const [{resources: [one]}] = await viewer.singleGroup('services.iam.password_policy', source)
    assert.deepEqual([one.path, one.href, plain(one.fields)], ['services.iam.password_policy', '#services.iam.password_policy', {a: 1}])
    for (const name of ['other', 'gone']) assert.equal((await viewer.singleGroup(`services.iam.${name}`, source))[0].resources, null)
})

test('a declaration has one way to name its resources', () => {
    const named = more => viewer.declarationMistake({unread: [], sections: [{kind: 'tree', title: 'T'}], ...more})
    assert.deepEqual([{name: 'a.b'}, {place: 'regions'}, {single: 'Password policy'}].map(named), [null, null, null])
    for (const wrong of [{}, {name: 'a', single: 'x'}, {place: ''}, {single: 7}]) assert.match(named(wrong), /"name"/)
})

test('a heading without lines is left out, and one with a number stays', () => {
    const fields = [{kind: 'text', label: 'X', path: 'a', when: 'a'}]
    const headings = (values, more) => viewer.resourceSections({...resource, fields: values}, {sections: [{kind: 'fields', title: 'T', fields, ...more}]},
        context).filter(Boolean).slice(0, -1).map(textOf)  // The last one is "All fields".
    assert.equal(headings({}).length, 0)
    assert.deepEqual(plain(headings({a: 1})), ['TX: 1'])
    assert.equal(headings({b: 0}, {count: 'b'}).length, 1)
})
