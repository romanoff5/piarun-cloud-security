'use strict'
/* Finds out which fields of a resource a page of today's report shows: it changes one value in the results, draws the page
 * again, and compares what can be read. Runs in the browser, in a report with the old pages.
 *
 *   fieldsOf([type, names])    type: path of the page. names: the way to the resource in the results.
 *                              Gives {path of a field: one of KINDS}, or {error: why there is no page}.
 */
{
    const KINDS = ['shown', 'closed', 'look', 'missing']
    const PARTS = ['single-column', 'double-column-left', 'double-column-right']
    const steady = text => text.replace(/\s+/g, ' ')

    /** What the page says, what it has in closed parts too, and how it looks. */
    async function draw(type) {
        const place = document.querySelector('#report-page')
        loadedConfigArray.length = 0
        currentResourcePath = ''
        for (const id of PARTS) document.getElementById(id).replaceChildren()
        Piarun.pages.leave()
        await Piarun.pages.show(type, place)
        return [place.innerText, place.textContent, place.innerHTML].map(steady)
    }

    /** Names of resources, such as IDs, ARNs and ports, stand for each other. Names of fields can have digits too. */
    const general = (name, node) => Array.isArray(node) ? '[]' : /[-:/. ]|^\d+$/.test(name) ? '*' : name

    const hasParts = value => value !== null && typeof value === 'object' && Object.keys(value).length > 0

    /** [path, object, name] of each value without values below it. */
    function* leaves(node, path = []) {
        for (const name of Object.keys(node)) {
            const below = [...path, general(name, node)]
            if (hasParts(node[name])) yield* leaves(node[name], below)
            else yield [below.join('.').replaceAll('.[]', '[]'), node, name]
        }
    }

    /** Another value of the same kind, which no other field has. */
    const other = value => typeof value === 'boolean' ? !value : typeof value === 'number' ? value + 70707 : 'Zq-changed-zQ'

    const outcome = (before, after) => KINDS[[0, 1, 2].find(level => before[level] !== after[level]) ?? 3]

    async function effectOf(type, node, name, before) {
        const value = node[name]
        node[name] = other(value)
        try {
            return outcome(before, await draw(type))
        } catch {  // The page needs this value to be drawn at all.
            return 'look'
        } finally {
            node[name] = value
        }
    }

    /** The page as it is, or an error if it says nothing about a resource. */
    async function pageOf(type) {
        await draw(type)  // The first page of a report still has parts of the findings beside it.
        const page = await draw(type), again = await draw(type)
        if (page.some((text, level) => text !== again[level])) throw new Error('The page is different each time.')
        if (page[0].includes('The report has no details for this page.')) throw new Error('A list without details.')
        return page
    }

    /** The best outcome counts if several values have the same path. */
    const better = (now, known) => known === undefined || KINDS.indexOf(now) < KINDS.indexOf(known)

    async function fieldsOf([type, names]) {
        const found = {}
        try {
            const before = await pageOf(type)
            for (const [path, node, name] of leaves(names.reduce((node, part) => node[part], runResults))) {
                const now = await effectOf(type, node, name, before)
                if (better(now, found[path])) found[path] = now
            }
            return found
        } catch (error) {
            return {error: String(error.message ?? error)}
        }
    }

    Object.assign(globalThis, {fieldsOf, leaves, other})  // new_pages.js compares in the same way.
}
