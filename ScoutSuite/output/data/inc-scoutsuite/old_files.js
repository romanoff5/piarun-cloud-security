'use strict'
/* The resources of an open page as a file, for old_pages.js. */
globalThis.Piarun ??= {}
{
    const quoted = /^"(.*)"$/

    /** What the report server has for these names, or undefined if there is nothing. */
    async function ask(kind, names) {
        const answer = await fetch(`${kind}?key=${encodeURIComponent(createQuery(...names))}`)
        if (answer.status === 404) return undefined
        if (!answer.ok) throw new Error(`The report server answered with ${answer.status}.`)
        return (await answer.json()).data
    }

    /** As getValueAt, from the report server: the page has only the part of a list that it shows. */
    async function stored(names) {
        const place = names.indexOf('id')
        if (place < 0) return ask('full', names)
        const found = [], before = names.slice(0, place)
        for (const name of (await ask('data', before))?.keys ?? []) {
            found.push(...Object.values(await stored([...before, name, ...names.slice(place + 1)]) ?? {}))
        }
        return found
    }

    /** The resources behind the items of a finding. An item can name a part of a resource, so one resource can be there twice. */
    async function flagged(path, valueAt) {
        const length = getResourcePath(path).split('.').length
        const found = []
        for (const item of getValueAt(path)) found.push(await valueAt(['services', ...item.split('.').slice(0, length)]))
        return found
    }

    async function resourcesOf(path, isStored) {
        const valueAt = names => isStored ? stored(names) : getValueAt(names.join('.'))
        if (path.endsWith('.items')) return flagged(path, valueAt)
        if (path.endsWith('.view')) return [await valueAt(path.split('.').slice(0, -1))]
        return Object.values(await valueAt(path.split('.')) ?? {})
    }

    /** A text as it is, and everything with parts as JSON. */
    const cell = value => typeof value === 'number' ? value : (JSON.stringify(value) ?? '').replace(quoted, '$1')

    function table(resources) {
        const names = [...new Set(resources.flatMap(resource => Object.keys(resource)))]
        return [names, ...resources.map(resource => names.map(name => Object.hasOwn(resource, name) ? cell(resource[name]) : ''))]
    }

    /** Named after the finding, or the part of the address before the type. An incomplete file is not saved. */
    async function saveOldPage(path, format, isStored) {
        const resources = await resourcesOf(path, isStored), name = `${path.split('.').at(-2)}.${format}`
        if (resources.some(resource => resource === undefined)) throw new Error('A resource of this page is not in the results.')
        if (format === 'json') Piarun.saveFile(name, JSON.stringify(resources), 'application/json')
        else Piarun.saveFile(name, Piarun.csv(table(resources)), 'text/csv;charset=utf-8')
    }

    Object.assign(Piarun, {saveOldPage})
}
