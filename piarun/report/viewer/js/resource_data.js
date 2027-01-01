'use strict'
/* The resources of one type with the places that they are in, from the results or from the report server.
 *
 *   type     path of a page in the list of contents. "id" in it stands for any name: services.rds.regions.id.vpcs.id.subnet_groups
 *   group    {places: [[part of the path, name]], resources: [...] or null if the results have no such list}
 *
 * All of them or an error that names the part: a list must not look complete if something of it did not arrive.
 */
globalThis.Piarun ??= {}
{
    const {isObject} = Piarun

    const SEPARATOR = '¤'  // Between the names in a question to the report server.
    const TOO_LARGE = 413, NOT_THERE = 404
    const AT_ONCE = 6  // Questions to the report server.

    /** What has names below it. Reading a name that is not there gives undefined, also for names that every object has. */
    /** What an object has under a name, or a list at a number. */
    const below = (node, name) => (isObject(node) || (Array.isArray(node) && /^\d+$/.test(name))) && Object.hasOwn(node, name)
        ? node[name] : undefined

    const fromFile = results => ({
        names: async path => Object.keys(path.reduce(below, results) ?? {}),
        list: async path => path.reduce(below, results),
    })

    /** optional: whether the results can be without this path. Then there is no data. */
    async function ask(question, path, optional = false) {
        const fail = problem => { throw new Error(`The report server ${problem} for ${path.join('.')}.`) }
        const answer = await fetch(`${question}?key=${encodeURIComponent(path.join(SEPARATOR))}`).catch(() => fail('did not answer'))
        if (answer.status === TOO_LARGE) return {tooLarge: true}
        if (optional && answer.status === NOT_THERE) return {}
        if (!answer.ok) fail(`answered with ${answer.status}`)
        const {data} = await answer.json().catch(() => fail('sent a damaged answer')) ?? {}
        return data === undefined ? fail('sent no data') : {data}
    }

    /** The answers to questions in the order of the questions. Only a few are asked at the same time. */
    async function inTurn(list, action) {
        const answers = []
        for (let start = 0; start < list.length; start += AT_ONCE) {
            answers.push(...await Promise.all(list.slice(start, start + AT_ONCE).map(action)))
        }
        return answers
    }

    /** Every resource alone, if all of them together are too large for one answer. */
    async function oneByOne(path, names) {
        return Object.fromEntries(await inTurn(names, async name => {
            const {data, tooLarge} = await ask('full', [...path, name])
            if (tooLarge) throw new Error(`The resource ${[...path, name].join('.')} is too large for the report server.`)
            return [name, data]
        }))
    }

    const fromServer = {
        async names(path) {
            const {data} = await ask('data', path)
            if (!Array.isArray(data?.keys)) throw new Error(`The report server sent no names for ${path.join('.')}.`)
            return data.keys
        },
        async list(path) {
            const names = await fromServer.names(path.slice(0, -1))
            if (!names.includes(path.at(-1))) return undefined
            const {data, tooLarge} = await ask('full', path)
            return tooLarge ? oneByOne(path, await fromServer.names(path)) : data
        },
    }

    const addressOf = names => `#${names.map(name => encodeURI(name).replaceAll('#', '%23')).join('.')}`

    /** The path of a type with the first names filled in: services.rds.regions.eu-west-1.vpcs.id.subnet_groups */
    function partPath(type, names) {
        const rest = [...names]
        return type.split('.').map(part => part === 'id' ? rest.shift() ?? part : part)
    }

    function resourcesIn(list, path, places) {
        if (list === undefined || list === null) return null
        if (!isObject(list)) throw new Error(`The results have no list of resources at ${path.join('.')}.`)
        return Object.entries(list).map(([key, fields]) => {
            const address = [...path, key, 'view']
            return {key, fields, places: new Map(places), path: address.join('.'), href: addressOf(address)}
        })
    }

    /** The page of a type with "single" in its declaration is about one object. */
    async function singleGroup(type, source) {
        const fields = await source.list(type.split('.'))
        const resource = {key: type.split('.').at(-1), fields, places: new Map(), path: type, href: addressOf(type.split('.'))}
        return [{places: [], resources: isObject(fields) ? [resource] : null}]
    }

    /** Every place of a type, one after the other, in the order of the results. */
    async function groupsOf(type, source, path = [], rest = type.split('.'), places = []) {
        const next = rest.indexOf('id')
        if (next < 0) {
            const full = [...path, ...rest]
            return [{places, resources: resourcesIn(await source.list(full), full, places)}]
        }
        const here = [...path, ...rest.slice(0, next)], groups = []
        for (const name of await source.names(here)) {
            groups.push(...await groupsOf(type, source, [...here, name], rest.slice(next + 1), [...places, [here.at(-1), name]]))
        }
        return groups
    }

    const resourceSource = (results, stored) => stored === 'db' ? fromServer : fromFile(results)

    Object.assign(Piarun, {addressOf, ask, below, groupsOf, inTurn, partPath, resourceSource, singleGroup})
}
