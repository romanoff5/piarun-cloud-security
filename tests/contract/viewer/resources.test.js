'use strict'
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const {test} = require('node:test')
const {load, plain} = require('./load.js')

const viewer = load(['results', 'dom', 'declarations', 'resource_data', 'resource_values', 'resource_sections'])
const FOLDER = path.join(__dirname, '../../../piarun/report/resource_types')
const files = fs.readdirSync(FOLDER, {recursive: true}).filter(name => name.endsWith('.json'))
const declared = files.flatMap(name => Object.entries(JSON.parse(fs.readFileSync(path.join(FOLDER, name), 'utf-8'))))

const good = () => ({name: 'name', unread: [{fields: ['key'], status: 'details_status'}], sections: [
    {kind: 'fields', title: 'Information', fields: [{kind: 'text', label: 'Key', path: 'key'}]}]})

test('every declaration of the package is one that the viewer can read', () => {
    assert.ok(declared.length >= 4)
    for (const [type, declaration] of declared) assert.equal(viewer.declarationMistake(declaration), null, type)
})

test('a broken declaration is named', () => {
    assert.equal(viewer.declarationMistake(good()), null)
    const section = change => ({...good(), sections: [{...good().sections[0], ...change}]})
    const field = change => section({fields: [{kind: 'text', label: 'Key', path: 'key', ...change}]})
    for (const [broken, reason] of [
        [null, /not an object/], [{...good(), name: ''}, /"name"/], [{...good(), sections: []}, /sections/], [{...good(), unread: {}}, /unread/],
        [{...good(), script: 'x'}, /unknown property "script"/], [section({kind: 'html'}), /unknown kind "html"/],
        [section({kind: 'constructor'}), /unknown kind/], [section({title: undefined}), /"title"/], [section({fields: []}), /"fields"/],
        [field({kind: 'html'}), /unknown kind "html"/], [field({path: 'a..b'}), /"path" of "Key"/], [field({path: 7}), /"path"/],
        [field({run: 'x'}), /unknown property "run"/], [field({kind: 'choice'}), /"yes"/], [field({kind: 'link', type: 'x'}), /"type"/],
        [{...good(), unread: [{status: 'x'}]}, /"fields"/], [{...good(), unread: ['x']}, /not an object/]]) {
        assert.match(viewer.declarationMistake(broken) ?? 'no mistake', reason)
    }
})

test('which types have a page here', () => {
    viewer.resourceTypes = {aws: {'services.a.b': good(), 'services.a.c': {...good(), name: null}}}
    assert.ok(viewer.isDeclared('aws', 'services.a.b') && viewer.isDeclared('aws', 'services.a.c'))
    for (const [provider, type] of [['gcp', 'services.a.b'], ['aws', 'services.a.d'], ['aws', 'constructor'], ['constructor', 'name'], [undefined, 'x']]) {
        assert.equal(viewer.isDeclared(provider, type), false)
    }
    assert.throws(() => viewer.declarationOf('aws', 'services.a.c'), /description of this page is damaged/)
    for (const nothing of [undefined, null, [], 'x', {aws: null}]) {
        viewer.resourceTypes = nothing
        assert.equal(viewer.isDeclared('aws', 'services.a.b'), false)
    }
})

const TYPE = 'services.rds.regions.id.vpcs.id.groups'
const results = {services: {rds: {regions: {
    'eu-west-1': {vpcs: {'vpc-1': {groups: {'a.b': {name: 'x'}, '100%#': {}}}, 'vpc-2': {groups: {}}}},
    'us-east-1': {vpcs: {'vpc-3': {}}}, 'sa-east-1': {}}}}}

test('each place of a type with its resources, and the place whose list is missing', async () => {
    const groups = await viewer.groupsOf(TYPE, viewer.resourceSource(results, 'js'))
    assert.deepEqual(plain(groups.map(({places, resources}) => [places.map(([, name]) => name), resources?.map(({path: address}) => address) ?? null])), [
        [['eu-west-1', 'vpc-1'], ['services.rds.regions.eu-west-1.vpcs.vpc-1.groups.a.b.view', 'services.rds.regions.eu-west-1.vpcs.vpc-1.groups.100%#.view']],
        [['eu-west-1', 'vpc-2'], []], [['us-east-1', 'vpc-3'], null]])
    const [, second] = groups[0].resources
    assert.equal(decodeURIComponent(second.href.slice(1)), second.path)
    assert.equal(second.href.lastIndexOf('#'), 0)
    assert.equal(second.places.get('vpcs'), 'vpc-1')
    await assert.rejects(viewer.groupsOf('services.x', viewer.resourceSource({services: {x: ['a']}}, 'js')), /no list of resources/)
})

test('the path of a type with the first names filled in', () => {
    assert.equal(viewer.partPath(TYPE, ['r']).join('.'), 'services.rds.regions.r.vpcs.id.groups')
    assert.equal(viewer.partPath(TYPE, ['r', 'v']).join('.'), 'services.rds.regions.r.vpcs.v.groups')
})

test('what is left when some fields are shown', () => {
    const value = {a: 1, b: {c: null, d: [{e: 1, f: 2}, {e: 3}]}, g: [], h: {i: 1}}
    const left = (...paths) => plain(viewer.remaining(value, paths.map(path => path === '' ? [] : path.split('.'))) ?? 'nothing')
    assert.deepEqual(left(), value)
    assert.deepEqual(left('a', 'b.d.*.e', 'h.i'), {b: {c: null, d: {0: {f: 2}}}, g: []})
    assert.deepEqual(left('b', 'x.y'), {a: 1, g: [], h: {i: 1}})
    assert.equal(left(''), 'nothing')
    assert.equal(left('a', 'b', 'g', 'h'), 'nothing')
    const hostile = JSON.parse('{"__proto__": {"x": 1}, "a": 1}')
    assert.deepEqual(Object.keys(viewer.remaining(hostile, [['a']])), ['__proto__'])
})

test('which fields nobody could read', () => {
    const rules = [{status: 'details', fields: ['a']}, {names: 'unreadable', fields: ['b', 'c']}, {fields: ['d']}]
    const unread = fields => ['a', 'b', 'c', 'd', 'e'].filter(name => viewer.isUnread(fields, name, rules)).join('')
    assert.equal(unread({}), '')
    assert.equal(unread({details: 'complete', unreadable: [], d: false, e: null}), '')
    assert.equal(unread({details: 'failed', unreadable: ['c'], d: null}), 'acd')
    assert.equal(unread({details: null, unreadable: 'b'}), '')
})
