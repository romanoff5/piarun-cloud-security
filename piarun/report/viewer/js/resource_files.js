'use strict'
/* The files of a resource page: every field of the resources that the page shows, also of those in "All fields".
 *
 *   csv     a row for each resource and a column for each name of a field, in the order of the results. An empty cell: the
 *           resource has no such field. Everything else is in the cell as JSON, a text without the quotes around it.
 *   json    a list of the resources as they are in the results.
 *
 * Both begin with the places of the resource, such as its Region, which the results have only in the address of the resource.
 */
globalThis.Piarun ??= {}
{
    const {csv, isObject} = Piarun

    // What Windows, macOS or Linux refuse in a name, and characters that change the direction of the text around them.
    const REFUSED = /[<>:"/\\|?*\p{Cc}\u200e\u200f\u202a-\u202e\u2066-\u2069]/gu
    const LONGEST = 150  // Characters. With an ending it fits into the 255 bytes of a name, if most of them are Latin.

    const safeName = text => [...text.toWellFormed().replaceAll(REFUSED, '_')].slice(0, LONGEST).join('').replace(/[. ]+$/, '')

    const isSingle = path => path.endsWith('.view')

    /** The type, and each place and the resource that the address names: sqs-queues-eu-west-1. */
    function fileName({path, type}, resources) {
        const [, service, ...parts] = type.split('.'), given = path.split('.')
        const named = type.split('.').flatMap((part, number) => part === 'id' && given[number] !== 'id' ? [given[number]] : [])
        return [service, parts.at(-1), ...isSingle(path) ? [...resources[0].places.values(), resources[0].key] : named].join('-')
    }

    /** A text is written as in JSON, so a line break stays in its row. */
    const escaped = text => JSON.stringify(text).slice(1, -1)

    function cell(fields, name) {
        if (!Object.hasOwn(fields, name)) return ''
        const value = fields[name]
        return typeof value === 'string' ? escaped(value) : typeof value === 'number' ? value : JSON.stringify(value)
    }

    function table(objects) {
        const names = [...new Set(objects.flatMap(Object.keys))]
        return csv([names, ...objects.map(fields => names.map(name => cell(fields, name)))])
    }

    const PLACES = {regions: 'Region', vpcs: 'VPC'}  // {part of the path: name in the file}. Other parts keep their own.

    /** The fields of each resource with its places in front. A field of the resource is never replaced, in none of them. */
    function withPlaces(resources) {
        const taken = new Set(resources.flatMap(({fields}) => Object.keys(fields))), names = new Map()
        for (const part of new Set(resources.flatMap(({places}) => [...places.keys()]))) {
            let name = PLACES[part] ?? part
            while (taken.has(name)) name += ' (place)'
            taken.add(name)
            names.set(part, name)
        }
        return resources.map(({fields, places}) => ({
            ...Object.fromEntries([...places].map(([part, place]) => [names.get(part), place])), ...fields}))
    }

    const FORMATS = {
        csv: {write: table, media: 'text/csv;charset=utf-8'},
        json: {write: objects => JSON.stringify(objects), media: 'application/json'},
    }

    /** Some resources have their name only in the address, for example an address on the internet. key: what this name is. */
    const withName = (resources, key) => resources.map(resource => ({
        ...resource, places: key === undefined || resource.places.has(key) ? resource.places : new Map([...resource.places, [key, resource.key]])}))

    /** {name, text, media} of the file for a page with these resources. format: csv or json. key: "place" of the declaration. */
    function resourceFile(page, resources, format, key) {
        if (isSingle(page.path) && !resources.length) throw new Error('This resource is not in the report.')
        const wrong = resources.find(({fields}) => !isObject(fields))
        if (wrong) throw new Error(`${wrong.path} is no resource with fields.`)
        return tableFile(fileName(page, resources), withName(resources, key), format)
    }

    /** The same for any rows with {places, fields}. name: without its ending. */
    function tableFile(name, rows, format) {
        const {write, media} = FORMATS[format]
        return {name: `${safeName(name)}.${format}`, text: write(withPlaces(rows)), media}
    }

    Object.assign(Piarun, {resourceFile, tableFile})
}
