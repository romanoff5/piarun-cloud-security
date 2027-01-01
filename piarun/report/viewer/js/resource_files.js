'use strict'
/* The files of a resource page: every field of the resources that the page shows, also of those in "All fields".
 *
 *   csv     a row for each resource and a column for each name of a field, in the order of the results. An empty cell: the
 *           resource has no such field. Everything else is in the cell as JSON, a text without the quotes around it.
 *   json    a list of the resources as they are in the results.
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

    const FORMATS = {
        csv: {write: table, media: 'text/csv;charset=utf-8'},
        json: {write: objects => JSON.stringify(objects), media: 'application/json'},
    }

    /** {name, text, media} of the file for a page with these resources. format: csv or json. */
    function resourceFile(page, resources, format) {
        if (isSingle(page.path) && !resources.length) throw new Error('This resource is not in the report.')
        const wrong = resources.find(({fields}) => !isObject(fields))
        if (wrong) throw new Error(`${wrong.path} is no resource with fields.`)
        const {write, media} = FORMATS[format]
        return {name: `${safeName(fileName(page, resources))}.${format}`, text: write(resources.map(({fields}) => fields)), media}
    }

    Object.assign(Piarun, {resourceFile})
}
