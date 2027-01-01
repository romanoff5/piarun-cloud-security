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
    const {ask, askAll, isObject} = Piarun

    /** What has names below it. Reading a name that is not there gives undefined, also for names that every object has. */
    /** What an object has under a name, or a list at a number. */
    const below = (node, name) => (isObject(node) || (Array.isArray(node) && /^\d+$/.test(name))) && Object.hasOwn(node, name)
        ? node[name] : undefined

    const fromFile = results => ({
        names: async path => Object.keys(path.reduce(below, results) ?? {}),
        list: async path => path.reduce(below, results),
    })

    const fromServer = {
        async names(path) {
            const {data} = await ask('data', path)
            if (!Array.isArray(data?.keys)) throw new Error(`The report server sent no names for ${path.join('.')}.`)
            return data.keys
        },
        async list(path) {
            const names = await fromServer.names(path.slice(0, -1))
            if (!names.includes(path.at(-1))) return undefined
            return askAll(path)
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

    Object.assign(Piarun, {addressOf, below, groupsOf, partPath, resourceSource, singleGroup})
}
