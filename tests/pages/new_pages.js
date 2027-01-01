'use strict'
/* Which fields of a resource a page of piarun.report shows. Like fields.js, which it needs: it changes one value in the results,
 * draws the page again, and compares what can be read. Every closed part is open.
 *
 *   newFieldsOf([type, names])    Gives {path of a field: page, all or missing}. all: only in "All fields".
 *   linesWith([type, names, field, label, values])    Gives the line of a field for each of these values, and without the field.
 */
{
    const steady = text => text.replace(/\s+/g, ' ')
    const resourceOf = names => names.reduce((node, part) => node[part], runResults)

    /** [what the page says above "All fields", what it says there] for every resource, or for those of a path. */
    async function draw(type, path = type) {
        const place = document.querySelector('#report-page')
        place.replaceChildren()
        await Piarun.drawResources({type, path}, place, runResults)
        const parts = [...place.querySelectorAll('details')]
        await Promise.all(parts.map(part => new Promise(done => {
            part.addEventListener('toggle', done, {once: true})
            part.open = true
        })))
        const all = parts.filter(part => part.querySelector('summary').innerText.startsWith('All fields'))
        const last = all.map(part => part.innerText).join('\n')
        all.forEach(part => part.remove())
        return [place.innerText, last]
    }

    async function changedParts(type, node, name, before) {
        const value = node[name]
        node[name] = other(value)
        const after = await draw(type)
        node[name] = value
        return ['page', 'all'].find((_, part) => steady(after[part]) !== steady(before[part])) ?? 'missing'
    }

    async function newFieldsOf([type, names]) {
        const found = {}, before = await draw(type), order = ['page', 'all', 'missing']
        for (const [path, node, name] of leaves(resourceOf(names))) {
            const now = await changedParts(type, node, name, before)
            if (!(path in found) || order.indexOf(now) < order.indexOf(found[path])) found[path] = now
        }
        return found
    }

    async function linesWith([type, names, field, label, values]) {
        const node = resourceOf(names), value = node[field], lines = []
        for (const number of [...values.keys(), null]) {
            if (number === null) delete node[field]
            else node[field] = values[number]
            const text = (await draw(type, [...names, 'view'].join('.'))).join('\n').split('\n')
            lines.push(text.find(line => line.trim().startsWith(label))?.trim() ?? null)
        }
        node[field] = value
        return lines
    }

    Object.assign(globalThis, {newFieldsOf, linesWith})
}
