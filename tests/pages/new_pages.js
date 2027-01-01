'use strict'
/* Which fields of a resource a page of piarun.report shows. Like fields.js, which it needs: it changes one value in the results,
 * draws the page again, and compares what can be read. Every closed part is open.
 *
 *   newFieldsOf([type, names, needed])    Gives {path of a field: page, all or missing}. all: only in "All fields".
 *   bothPages(type)    Gives the text of the former page and of the new one, with closed parts closed.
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

    async function changedParts(pages, node, name, before) {
        const value = node[name]
        node[name] = other(value)
        const after = await draw(...pages)
        node[name] = value
        return ['page', 'all'].find((_, part) => steady(after[part]) !== steady(before[part])) ?? 'missing'
    }

    /** {path: page or all} for texts and numbers. All of them change at once, each to a value that no other has. */
    async function saidAtOnce(pages, all) {
        const marked = all.filter(([, node, name]) => ['string', 'number'].includes(typeof node[name]))
        const kept = marked.map(([, node, name]) => node[name])
        marked.forEach(([, node, name], number) => { node[name] = typeof node[name] === 'number' ? 70707000 + number : `Zq${number}qZ` })
        const words = (await draw(...pages)).map(text => new Set(text.match(/Zq\d+qZ|70707\d{3}/g)))
        marked.forEach(([, node, name], number) => { node[name] = kept[number] })
        const found = {}
        for (const [part, place] of [[1, 'all'], [0, 'page']]) {  // The page itself counts more, so it is the last one.
            marked.forEach(([path], number) => {
                if (words[part].has(`Zq${number}qZ`) || words[part].has(String(70707000 + number))) found[path] = place
            })
        }
        return found
    }

    /** needed: paths that have to be on the page. One that was not found there is changed alone, as it can have another form. */
    async function newFieldsOf([type, names, needed]) {
        // The page of this resource alone: all others would only take time. A page about one object has no other address.
        const pages = [type, names.join('.') === type ? type : [...names, 'view'].join('.')]
        const before = await draw(...pages), all = [...leaves(resourceOf(names))], order = ['page', 'all', 'missing']
        const found = await saidAtOnce(pages, all), done = path => found[path] === 'page' || (found[path] && !needed.includes(path))
        for (const [path, node, name] of all) {
            if (done(path)) continue  // The best place of several values with the same path counts.
            const now = await changedParts(pages, node, name, before)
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

    async function bothPages(type) {
        const place = document.querySelector('#report-page')
        loadedConfigArray.length = 0
        currentResourcePath = ''
        Piarun.pages.leave()
        const former = await Piarun.pages.show(type, place).then(() => place.innerText, () => '')  // Some have no page at all.
        Piarun.pages.leave()
        place.replaceChildren()
        await Piarun.drawResources({type, path: type}, place, runResults)
        return [former, place.innerText]
    }

    Object.assign(globalThis, {bothPages, newFieldsOf, linesWith})
}
