'use strict'
/* The status of a service as a word and a colour. Only a service that says so has passed. */
globalThis.Piarun ??= {}
{
    const {words} = Piarun

    const hasGaps = details => details.incomplete_rules > 0 || details.collection_issues > 0

    const issues = details => ({
        look: details.max_level === 'danger' ? 'danger' : 'warning', word: hasGaps(details) ? 'Issues found (incomplete)' : 'Issues found'})

    const KNOWN = {
        issues,
        passed: details => hasGaps(details) ? KNOWN.incomplete() : {look: 'good', word: 'Passed'},
        incomplete: () => ({look: 'incomplete', word: 'Incomplete'}),
        review_required: () => ({look: 'review', word: 'Policy review required'}),
        not_in_use: () => ({look: 'notused', word: 'Not in use'}),
        not_assessed: () => ({look: 'unknown', word: 'Not assessed'}),
    }

    /** details: the entry of last_run.summary. Earlier reports have no status, and a later one can have a new one. */
    function serviceStatus(details) {
        const {status} = details
        if (typeof status === 'string' && Object.hasOwn(KNOWN, status)) return KNOWN[status](details)
        if (status === undefined && details.flagged_items > 0) return issues(details)
        return {look: 'incomplete', word: status ? `${words(String(status))} (not verified)` : 'Not verified'}
    }

    Object.assign(Piarun, {serviceStatus})
}
