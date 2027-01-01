'use strict'
/* Questions to the report server about results in a database.
 *
 * An answer has a limit. What does not fit arrives in parts, and a part that is still too large in parts of its own. The caller gets
 * all of it or an error that names the path: something must not look complete if a piece of it did not arrive.
 */
globalThis.Piarun ??= {}
{
    const {isObject} = Piarun

    const SEPARATOR = '¤'  // Between the names in a question.
    const TOO_LARGE = 413, NOT_THERE = 404
    const AT_ONCE = 6

    const nameOf = path => path.join('.') || 'the summary'

    function failure(path, problem) {
        return new Error(`The report server ${problem}${path.length ? ` for ${nameOf(path)}` : ''}.`)
    }

    function addressOf(question, path, parameters) {
        const query = Object.entries(parameters).map(([name, value]) => `${name}=${value}`)
        if (path.length) query.unshift(`key=${encodeURIComponent(path.join(SEPARATOR))}`)
        return query.length ? `${question}?${query.join('&')}` : question
    }

    /** {data}, {tooLarge: true}, or {} if the results can be without this path and are. parameters: more of the question. */
    async function ask(question, path, optional = false, parameters = {}) {
        const answer = await fetch(addressOf(question, path, parameters)).catch(() => { throw failure(path, 'did not answer') })
        if (answer.status === TOO_LARGE) return {tooLarge: true}
        if (optional && answer.status === NOT_THERE) return {}
        if (!answer.ok) throw failure(path, `answered with ${answer.status}`)
        const {data} = await answer.json().catch(() => { throw failure(path, 'sent a damaged answer') }) ?? {}
        if (data === undefined) throw failure(path, 'sent no data')
        return {data}
    }

    /** The answers to questions in the order of the questions. Only a few are asked at the same time. */
    async function inTurn(list, action) {
        const answers = []
        for (let start = 0; start < list.length; start += AT_ONCE) {
            answers.push(...await Promise.all(list.slice(start, start + AT_ONCE).map(action)))
        }
        return answers
    }

    /** The next entries. Every part must come closer to the end, so that a damaged answer does not ask for ever. */
    async function nextPart(path, start, source) {
        const {data: part, tooLarge} = await ask('part', path, false, {start, ...source})
        if (tooLarge) throw new Error(`One value of ${nameOf(path)} is too large for the report server.`)
        const goesOn = part?.next === null || (Number.isInteger(part?.next) && part.next > start)
        if (!isObject(part) || !goesOn || !Array.isArray(part.entries) || !['list', 'object'].includes(part.kind)) {
            throw failure(path, 'sent a damaged answer')
        }
        return part
    }

    /** All that is below a path, in the order of the results. source: {of: 'summary'} for a path of the summary. */
    async function inParts(path, source = {}) {
        const entries = []
        let start = 0, kind
        while (start !== null) {
            const part = await nextPart(path, start, source)
            for (const entry of part.entries) entries.push(entry)
            if (Object.hasOwn(part, 'large')) entries.push([part.large, await inParts([...path, part.large], source)])
            start = part.next
            kind = part.kind
        }
        return kind === 'list' ? entries.map(([, value]) => value) : Object.fromEntries(entries)
    }

    /** What the results have at a path, or undefined if they can be without it and are. */
    async function askAll(path, optional = false) {
        const {data, tooLarge} = await ask('full', path, optional)
        return tooLarge ? inParts(path) : data
    }

    /** The results without the lists of resources. Whoever shows them asks for them. */
    async function askSummary() {
        const {data, tooLarge} = await ask('summary', [])
        return tooLarge ? inParts([], {of: 'summary'}) : data
    }

    Object.assign(Piarun, {ask, askAll, askSummary, inTurn})
}
