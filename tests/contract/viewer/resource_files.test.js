'use strict'
const assert = require('node:assert/strict')
const {test} = require('node:test')
const {load, plain} = require('./load.js')

const viewer = load(['dom', 'results', 'csv', 'resource_files'])
const TYPE = 'services.sqs.regions.id.queues'
const REGION = [['regions', 'eu-west-1']]
const resource = (fields, key = 'k', places = []) => ({key, fields, places: new Map(places), path: `services.sqs.regions.eu-west-1.queues.${key}.view`})
const file = (objects, format = 'csv', path = TYPE) => viewer.resourceFile({path, type: TYPE}, objects.map(fields => resource(fields)), format)
/** The cell of one value under the column "a". */
const cell = value => file([{a: value}]).text.slice(2, -1)

test('a column for each name, in the order in which the resources have them', () => {
    assert.equal(file([{b: 1, a: 'x'}, {c: true, a: 'y'}]).text, 'b,a,c\n1,x,\n,y,true\n')
    assert.equal(file([]).text, '\n')
    const hostile = JSON.parse('{"__proto__": {"a": 1}, "constructor": "c", "": "x"}')
    assert.equal(file([hostile, {}]).text, '__proto__,constructor,\n"{""a"":1}",c,x\n,,\n')
})

test('the cell of each kind of value', () => {
    for (const [value, expected] of [[false, 'false'], [null, 'null'], [0, '0'], [-5, '-5'], [1e21, '1e+21'], ['', ''], ['  ', '  '], [[], '[]'],
        [{}, '{}'], [['=x', 1], '"[""=x"",1]"'], [{a: [null]}, '"{""a"":[null]}"'], ['é💡', 'é💡'], ['a"b,c', '"a\\""b,c"'], ['a\nb', 'a\\nb'],
        ['a\\b', 'a\\\\b'], ['a,b', '"a,b"']]) assert.equal(cell(value), expected)
})

test('no value and no name of a field is a formula', () => {
    for (const sign of '=+-@') {
        assert.equal(cell(`${sign}1`), `'${sign}1`)
        assert.equal(file([{[`${sign}cmd`]: 1}]).text, `'${sign}cmd\n1\n`)
    }
    for (const sign of '\t\r\n') assert.match(cell(`${sign}=1`), /^\\/)  // Written as two characters.
    assert.equal(cell('=a,"b"'), `"'=a,\\""b\\"""`)
})

test('the name of a column is the name of the field, without the form of JSON', () => {
    assert.equal(file([{'a"b': 1, 'c\nd': 2, 'e\\f': 3}]).text, '"a""b","c\nd",e\\f\n1,2,3\n')
})

test('a place never replaces a field with its name', () => {
    const save = (format, ...objects) => viewer.resourceFile({path: TYPE, type: TYPE}, objects.map(fields =>
        resource(fields, 'k', [['regions', '=r'], ['vpcs', 'v'], ['zones', 'z']])), format).text
    assert.equal(save('csv', {a: 1}), "Region,VPC,zones,a\n'=r,v,z,1\n")
    assert.equal(save('csv', {a: 1}, {Region: 'mine', region: 'x'}), "Region (place),VPC,zones,a,Region,region\n'=r,v,z,1,,\n'=r,v,z,,mine,x\n")
    assert.deepEqual(JSON.parse(save('json', {Region: 1, 'Region (place)': 2})), [
        {'Region (place) (place)': '=r', VPC: 'v', zones: 'z', Region: 1, 'Region (place)': 2}])
})

test('a JSON file has the resources as they are', () => {
    const objects = [{a: '=1', b: {c: [null, false]}}, {a: '<b>'}]
    const {text, media} = file(objects, 'json')
    assert.deepEqual(JSON.parse(text), objects)
    assert.equal(media, 'application/json')
    assert.equal(file([], 'json').text, '[]')
})

test('the same name in two Regions is two resources', () => {
    const two = [resource({arn: 'one'}, 'k', REGION), resource({arn: 'two'}, 'k', [['regions', 'us-east-1']])]
    assert.equal(viewer.resourceFile({path: TYPE, type: TYPE}, two, 'csv').text, 'Region,arn\neu-west-1,one\nus-east-1,two\n')
})

test('the name of a file has nothing that a system refuses', () => {
    const start = 'sqs-queues-eu-west-1-', named = key => viewer.resourceFile({path: `services.sqs.regions.r.queues.${key}.view`, type: TYPE}, [resource({}, key, REGION)], 'csv').name
    assert.equal(named('jobs.fifo'), `${start}jobs.fifo.csv`)
    assert.equal(named('a/b\\c:d*e?f"g<h>i|j\n\0k'), `${start}a_b_c_d_e_f_g_h_i_j__k.csv`)
    assert.equal(named('\u202efdp.exe'), `${start}_fdp.exe.csv`)
    assert.equal(named('a. . '), `${start}a.csv`)
    assert.equal(named('..'), `${start.slice(0, -1)}-.csv`)
    assert.equal(named('\ud800x'), `${start}\ufffdx.csv`)
    assert.equal([...named('💡'.repeat(500))].length, 154)
})

test('the name of a file says the type, and the places that the address names', () => {
    const named = (path, type = TYPE) => viewer.resourceFile({path, type}, [], 'csv').name
    assert.equal(named(TYPE), 'sqs-queues.csv')
    assert.equal(named('services.sqs.regions.eu-west-1.queues'), 'sqs-queues-eu-west-1.csv')
    const nested = 'services.rds.regions.id.vpcs.id.subnet_groups'
    assert.equal(named(nested, nested), 'rds-subnet_groups.csv')
    assert.equal(named('services.rds.regions.r.vpcs.id.subnet_groups', nested), 'rds-subnet_groups-r.csv')
    assert.equal(named('services.rds.regions.r.vpcs.vpc-1.subnet_groups', nested), 'rds-subnet_groups-r-vpc-1.csv')
    assert.equal(named('services.x.things', 'services.x.things'), 'x-things.csv')
})

test('no file of a resource that is not there, or that has no fields', () => {
    const page = {path: 'services.sqs.regions.r.queues.gone.view', type: TYPE}
    assert.throws(() => viewer.resourceFile(page, [], 'csv'), /not in the report/)
    for (const nothing of [null, 'x', ['a']]) assert.throws(() => file([{}, nothing]), /queues\.k\.view is no resource/)
})

const answers = table => async address => {
    const found = table[decodeURIComponent(address).replaceAll('¤', '.')]
    if (found === undefined) throw new TypeError('Failed to fetch')
    return {status: found.status ?? 200, ok: !found.status, json: async () => {
        if (found === 'damaged') throw new SyntaxError('Unexpected end')
        return found.status ? {} : {data: found.data}
    }}
}
const names = keys => ({data: {type: 'dict', keys}})
const START = {'data?key=services.sqs.regions': names(['r']), 'data?key=services.sqs.regions.r': names(['id', 'queues'])}
const LIST = 'services.sqs.regions.r.queues'

function fromServer(table) {
    const {groupsOf, resourceSource} = load(['results', 'resource_data'], {fetch: answers({...START, ...table})})
    return groupsOf(TYPE, resourceSource({}, 'db'))
}

test('everything from the report server, also if the answer is too large', async () => {
    const whole = await fromServer({[`full?key=${LIST}`]: {data: {a: {n: 1}, b: {n: 2}}}})
    const parts = await fromServer({[`full?key=${LIST}`]: {status: 413}, [`data?key=${LIST}`]: names(['a', 'b']),
        [`full?key=${LIST}.a`]: {data: {n: 1}}, [`full?key=${LIST}.b`]: {data: {n: 2}}})
    assert.deepEqual(plain(parts), plain(whole))
    assert.deepEqual(plain(whole[0].resources.map(({key, fields}) => [key, fields.n])), [['a', 1], ['b', 2]])
})

test('a part that does not arrive is an error with its name', async () => {
    const parts = {[`full?key=${LIST}`]: {status: 413}, [`data?key=${LIST}`]: names(['a', 'b']), [`full?key=${LIST}.a`]: {data: {n: 1}}}
    for (const [wrong, part, problem] of [
        [{}, `${LIST}.b`, 'did not answer'], [{[`full?key=${LIST}.b`]: {status: 500}}, `${LIST}.b`, 'answered with 500'],
        [{[`full?key=${LIST}.b`]: {status: 413}}, `${LIST}.b`, 'too large'], [{[`full?key=${LIST}.b`]: 'damaged'}, `${LIST}.b`, 'damaged answer'],
        [{[`full?key=${LIST}.b`]: {}}, `${LIST}.b`, 'no data'], [{[`data?key=${LIST}`]: {status: 413}}, LIST, 'no names'],
        [{'data?key=services.sqs.regions': {data: 'x'}}, 'services.sqs.regions', 'no names']]) {
        await assert.rejects(fromServer({...parts, ...wrong}), error => error.message.includes(part) && error.message.includes(problem))
    }
})

test('a resource whose name is only in the address has it in the file', () => {
    const page = {type: 'services.rds.external_attack_surface', path: 'services.rds.external_attack_surface'}
    const file = (format, key, places) => viewer.resourceFile(page, [resource({a: 1}, '192.0.2.1', places)], format, key).text
    assert.deepEqual(JSON.parse(file('json', 'address')), [{address: '192.0.2.1', a: 1}])
    assert.deepEqual(JSON.parse(file('json')), [{a: 1}])
    assert.deepEqual(JSON.parse(file('json', 'regions', [['regions', 'r']])), [{Region: 'r', a: 1}])
})
