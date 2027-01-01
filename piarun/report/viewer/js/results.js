'use strict'
/* The results of the scan: from the file beside the page, or from the report server if they are in a database. */
globalThis.Piarun ??= {}
{
    const NEWEST_SCHEMA = 1

    const isObject = value => value !== null && typeof value === 'object' && !Array.isArray(value)

    /** The results if the viewer can show them. An error names what is wrong. */
    function checked(results) {
        if (!isObject(results)) throw new Error('The file with the results is missing or damaged.')
        const version = results.report_schema_version ?? 0
        if (!Number.isInteger(version) || version < 0 || version > NEWEST_SCHEMA) {
            throw new Error(`This viewer cannot read results of schema version ${version}.`)
        }
        for (const part of ['services', 'last_run', 'metadata']) {
            if (!isObject(results[part])) throw new Error(`The results have no part "${part}".`)
        }
        return results
    }

    /** From a server the lists of resources are missing. Whoever shows them asks for them. */
    async function fromServer() {
        const answer = await fetch('summary')
        if (!answer.ok) throw new Error(`The report server answered with ${answer.status}.`)
        return (await answer.json()).data
    }

    async function loadResults() {
        const stored = document.documentElement.dataset.results
        return checked(stored === 'db' ? await fromServer() : globalThis.scoutsuite_results)
    }

    Object.assign(Piarun, {isObject, checkedResults: checked, loadResults})
}
