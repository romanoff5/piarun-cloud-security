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
    const TOO_LARGE = 413
    const AT_ONCE = 6  // Questions to the report server.

    /** What has names below it. Reading a name that is not there gives undefined, also for names that every object has. */
    const below = (node, name) => isObject(node) && Object.hasOwn(node, name) ? node[name] : undefined

    const fromFile = results => ({
        names: async path => Object.keys(path.reduce(below, results) ?? {}),
        list: async path => path.reduce(below, results),
    })

    async function ask(question, path) {
        const fail = problem => { throw new Error(`The report server ${problem} for ${path.join('.')}.`) }
        const answer = await fetch(`${question}?key=${encodeURIComponent(path.join(SEPARATOR))}`).catch(() => fail('did not answer'))
        if (answer.status === TOO_LARGE) return {tooLarge: true}
        if (!answer.ok) fail(`answered with ${answer.status}`)
        const {data} = await answer.json().catch(() => fail('sent a damaged answer')) ?? {}
        return data === undefined ? fail('sent no data') : {data}
    }

    /** Every resource alone, if all of them together are too large for one answer. */
    async function oneByOne(path, names) {
        const found = new Map()
        for (let start = 0; start < names.length; start += AT_ONCE) {
            await Promise.all(names.slice(start, start + AT_ONCE).map(async name => {
                const {data, tooLarge} = await ask('full', [...path, name])
                if (tooLarge) throw new Error(`The resource ${[...path, name].join('.')} is too large for the report server.`)
                found.set(name, data)
            }))
        }
        return Object.fromEntries(names.map(name => [name, found.get(name)]))  // In their order, not in that of the answers.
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

    Object.assign(Piarun, {addressOf, below, groupsOf, partPath, resourceSource})
}
