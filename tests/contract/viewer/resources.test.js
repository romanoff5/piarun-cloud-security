'use strict'
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const {test} = require('node:test')
const {load, plain} = require('./load.js')

const viewer = load(['results', 'stored_results', 'dom', 'declarations', 'resource_data', 'resource_others', 'resource_values', 'resource_fields', 'resource_tables', 'resource_sections'])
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
    const line = parts => section({fields: [{kind: 'line', label: 'Key', parts}]})
    const table = columns => ({...good(), sections: [{kind: 'table', title: 'T', path: 'a', columns}]})
    assert.equal(viewer.declarationMistake(line([{kind: 'text', path: 'a', before: ' ', when: 'b'}])), null)
    assert.equal(viewer.declarationMistake(table([{kind: 'name', label: 'x'}])), null)
    for (const [broken, reason] of [
        [null, /not an object/], [{...good(), name: ''}, /"name"/], [{...good(), sections: []}, /sections/], [{...good(), unread: {}}, /unread/],
        [{...good(), script: 'x'}, /unknown property "script"/], [section({kind: 'html'}), /unknown kind "html"/],
        [section({kind: 'constructor'}), /unknown kind/], [section({title: undefined}), /"title"/], [section({fields: []}), /"fields"/],
        [field({kind: 'html'}), /unknown kind "html"/], [field({path: 'a..b'}), /"path" of "Key"/], [field({path: 7}), /"path"/],
        [field({run: 'x'}), /unknown property "run"/], [field({kind: 'choice'}), /"yes"/], [field({kind: 'link', type: 'x'}), /"type"/],
        [field({when: ''}), /"when"/], [field({kind: 'line', parts: []}), /"path"|"parts"/], [line([{kind: 'html'}]), /"parts" of "Key"/],
        [line([{kind: 'text', path: 'a', run: 'x'}]), /"parts"/], [table([{kind: 'link', label: 'x', path: 'a'}]), /"columns"/],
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

test('a gap with words of its own, an empty value that is one, and null around a value', () => {
    const rules = [{status: 'state', read: ['api', 'absent'], fields: ['a']}, {empty: true, fields: ['b']}, {fields: ['c.d']}]
    const unread = fields => ['a', 'b', 'c.d'].filter(name => viewer.isUnread(fields, name, rules)).join('')
    assert.equal(unread({state: 'absent', b: {x: 1}, c: {}}), '')
    assert.equal(unread({state: 'failed', b: {}, c: null}), 'abc.d')
    assert.equal(unread({b: false, c: {d: 0}}), '')
    assert.equal(unread({b: [], c: {d: null}}), 'bc.d')
})

test('what the lines of a resource say completely, and what is left for "All fields"', () => {
    const left = (fields, value) => plain(viewer.remaining(value, fields.flatMap(field => viewer.shownPaths(field, value))) ?? 'nothing')
    const text = (path, more) => ({kind: 'text', label: 'x', path, ...more})
    assert.equal(left([text('a')], {a: 1}), 'nothing')
    assert.deepEqual(left([text('a', {when: 'b'})], {a: 1, b: false}), {a: 1, b: false})
    assert.deepEqual(left([text('a', {unless: 'b'})], {a: 1, b: [0]}), {a: 1, b: [0]})
    assert.deepEqual(left([{kind: 'date', label: 'x', path: 'a'}], {a: '2027-01-01'}), {a: '2027-01-01'})
    const each = {kind: 'each', path: 'a', parts: [{kind: 'text', path: 'b'}], fields: [text('c')]}
    assert.deepEqual(left([each], {a: [{b: 1, c: 2}, {b: 3, d: 4}, 'odd']}), {a: {1: {d: 4}}})  // The page has "odd" as it is.
    assert.equal(left([each], {a: []}), 'nothing')
    const plainEntry = {kind: 'each', path: 'a', parts: [{kind: 'text'}]}
    assert.equal(left([plainEntry], {a: ['x']}), 'nothing')
    assert.deepEqual(left([plainEntry], {a: {x: 1}}), {a: {x: 1}})  // The line has 1, but not that it is x.
    assert.deepEqual(left([{kind: 'each', path: 'a'}], {a: {x: 1}}), {a: {x: 1}})
    assert.equal(left([{kind: 'list', label: 'x', fields: [{kind: 'each', path: 'a'}]}], {a: ['x', {y: 1}]}), 'nothing')
    assert.deepEqual(left([{kind: 'line', label: 'x', parts: [text('a.b'), text('a.c', {when: 'a.c'})]}], {a: {b: 1, c: ''}}), {a: {c: ''}})
})

test('names and values of other services come from the report server only if the page needs them', async () => {
    const asked = [], answers = {'services¤iam¤roles': {r: {name: 'Role'}}, 'services¤s3¤state': 'complete'}
    const served = load(['results', 'stored_results', 'dom', 'resource_data', 'resource_values', 'resource_others'], {encodeURIComponent, fetch: async address => {
        const path = decodeURIComponent(address.split('key=')[1])
        asked.push(path)
        if (address.startsWith('part')) return {ok: true, status: 200, json: async () => ({data: {entries: [['p', {name: 'P'}]], next: null, kind: 'object'}})}
        const status = path === 'services¤iam¤policies' ? 413 : Object.hasOwn(answers, path) ? 200 : 404
        return {ok: status === 200, status, json: async () => ({data: answers[path]})}
    }})
    const holders = {kind: 'holders', path: 'roles', type: 'services.iam.roles', policies: 'services.iam.policies'}
    const declaration = {sections: [holders, {kind: 'fields', fields: ['state', 'gone'].map(name => ({kind: 'scan', path: `services.s3.${name}`}))}]}
    const known = {services: {iam: {roles_count: 1}}}, groups = fields => [{places: [], resources: null}, {places: [], resources: [{fields}]}]
    const withOthers = async (...all) => (await served.withOthers(known, ...all)).results
    assert.equal(await withOthers(declaration, groups({roles: {r: {}}}), 'js'), known)
    assert.deepEqual(asked, [])
    assert.deepEqual(plain(await withOthers(declaration, groups({}), 'db')), {services: {iam: {roles_count: 1}, s3: {state: 'complete'}}})
    assert.deepEqual(asked.splice(0), ['services¤s3¤state', 'services¤s3¤gone'])
    const found = plain(await withOthers(declaration, groups({roles: {r: {}}}), 'db'))
    assert.deepEqual(found.services.iam, {roles_count: 1, roles: {r: {name: 'Role'}}, policies: {p: {name: 'P'}}})
    assert.deepEqual(known, {services: {iam: {roles_count: 1}}})
})

test('names of linked resources and of places come from the report server, each list once', async () => {
    const asked = [], answers = {'services¤iam¤users': {u: {name: 'anna'}}, 'services¤vpc¤regions¤r¤vpcs¤v¤name': 'main'}
    const served = load(['results', 'stored_results', 'dom', 'resource_data', 'resource_values', 'resource_others'], {encodeURIComponent, fetch: async address => {
        const path = decodeURIComponent(address.split('key=')[1])
        asked.push(path)
        return {ok: Object.hasOwn(answers, path), status: Object.hasOwn(answers, path) ? 200 : 404, json: async () => ({data: answers[path]})}
    }})
    const users = {type: 'services.iam.users'}, declaration = {sections: [{kind: 'tree', title: 'T'}, {kind: 'fields', fields: [
        {kind: 'home', label: 'VPC', path: 'vpcs', type: 'services.vpc.regions.id.vpcs'}, {kind: 'each', path: 'members', link: users.type},
        {kind: 'each', path: 'a', parts: [{kind: 'named', ...users}]}, {kind: 'link', label: 'N', path: 'b', type: 'services.a.named', name: 'n'},
        {kind: 'link', label: 'I', path: 'b', type: 'services.a.ids', id: true}, {kind: 'link', label: 'G', path: 'gone', type: 'services.a.gone'},
        {kind: 'link', label: 'P', path: 'b', type: 'services.a.regions.id.vpcs.id.zones.id.c'}]}]}
    const groups = [{places: [['regions', 'r'], ['vpcs', 'v']], resources: [{fields: {members: ['u'], b: 1}}]}, {places: [['regions', 'r'], ['vpcs', 'w']], resources: []}]
    const {results: found, homes} = await served.withOthers({services: {}}, declaration, groups, 'db')
    assert.deepEqual(asked, ['services¤iam¤users', 'services¤vpc¤regions¤r¤vpcs¤v¤name'])
    assert.deepEqual(plain([found, [...homes]]), [{services: {iam: {users: {u: {name: 'anna'}}}}}, [['services.vpc.regions.r.vpcs.v', 'main']]])
})
