'use strict'
/* Finding addresses, recorded outcomes, and the filters of a service's finding list. */
globalThis.Piarun ??= {}
{
    const {findingItems, list, own, record, text} = Piarun.findingData
    const number = value => Number.isSafeInteger(value) && value >= 0
    const positive = value => number(value) && value > 0
    const word = value => typeof value === 'string' ? value.toLowerCase().replaceAll('-', '_').replaceAll(' ', '_') : ''
    const complete = value => ['complete', 'completed', 'read', 'evaluated', 'observed_complete'].includes(word(value))
    const partial = value => ['partial', 'incomplete', 'failed', 'denied', 'unknown', 'not_read', 'unsupported',
        'not_collected', 'not_selected', 'skipped', 'unavailable', 'not_assessed', 'not_verified_clean'].includes(word(value))
    const hasEntries = value => record(value) ? Object.keys(value).length > 0 : list(value).length > 0

    function findingAddress(path) {
        const found = /^services\.([^.]+)\.findings(?:\.(.+)\.items)?$/s.exec(path)
        return found ? {service: found[1], rule: found[2] ?? null} : null
    }

    function inService(scope, service) {
        const name = own(scope, 'service') ?? scope
        if (!text(name)) return true
        return [service, `services.${service}`, `service:${service}`, 'report', 'account', 'global', 'provider', 'scan'].some(prefix =>
            name === prefix || name.startsWith(`${prefix}.`) || name.startsWith(`${prefix}:`))
    }

    function collectionFor(results, service) {
        const collection = own(results, 'collection_status')
        const summary = own(own(own(results, 'last_run'), 'summary'), service)
        const coverage = list(own(own(collection, 'coverage_matrix'), 'rows')).filter(row => own(row, 'service') === service)
        const gaps = list(own(collection, 'issues')).filter(issue => inService(own(issue, 'scope'), service) &&
            inService(own(issue, 'service'), service))
        const unread = coverage.some(row => [row.status, row.zero_findings_interpretation].some(partial) || positive(row.unknown_resources) ||
            [row.collector_gaps, row.denied_actions, row.collection_issues].some(positiveOrEntries))
        const overall = {status: own(collection, 'status'), complete: own(collection, 'complete')}
        const unscoped = list(own(collection, 'issues')).length === 0 && coverage.length === 0 && !complete(own(summary, 'status'))
        const incomplete = gaps.length > 0 || unread || partial(own(summary, 'status')) ||
            unscoped && (overall.complete === false || partial(overall.status)) ||
            positiveOrEntries(own(summary, 'collection_issues'))
        const verified = !incomplete && (overall.complete === true || complete(overall.status) ||
            complete(own(summary, 'status')) || coverage.length > 0 && coverage.every(row =>
                [row.status, row.zero_findings_interpretation].some(complete)))
        return {gaps, coverage, summary, overall, incomplete, verified}
    }

    function positiveOrEntries(value) {
        return positive(value) || typeof value === 'string' && value.trim() !== '' || typeof value === 'object' &&
            value !== null && hasEntries(value)
    }

    function validSummary(data, counts) {
        const summary = own(data, 'evaluation_summary'), observations = own(summary, 'observations')
        const itemLists = ['items', 'excepted_items', 'undetermined_items', 'uncertain_exceptions', 'item_keys', 'finding_cards']
            .map(name => own(data, name))
        const numbers = [own(data, 'checked_items'), own(data, 'flagged_items'),
            ...['secure', 'insecure', 'unknown', 'not_applicable'].map(name => own(counts, name))]
        return [summary, counts].every(value => value === undefined || record(value)) &&
            [...itemLists, observations].every(value => value === undefined || Array.isArray(value)) &&
            numbers.every(value => value === undefined || number(value))
    }

    function completeness(data, rows, counts, collection) {
        if (!record(data) || collection.incomplete || partial(own(data, 'assessment_status')) || !validSummary(data, counts)) return false
        if (positive(own(counts, 'unknown')) || rows.some(row => !text(row.path) || row.kind === 'unknown' ||
            row.kind === 'unverified')) return false
        if (positive(own(counts, 'insecure')) && !rows.some(row => row.outcome === 'insecure')) return false
        const items = own(data, 'items'), flagged = own(data, 'flagged_items'), keys = own(data, 'item_keys')
        return !(number(flagged) && flagged !== (Array.isArray(items) ? items.length : 0)) &&
            (keys === undefined || Array.isArray(keys) && Array.isArray(items) && keys.length === items.length)
    }

    function statusOf({data, rows, counts, complete: read, flagged, level}, collection) {
        const saved = word(own(data, 'assessment_status'))
        if (!read) return 'incomplete'
        const review = saved === 'review' || level === 'review'
        if (flagged) return review ? 'review' : 'flagged'
        if (review || rows.some(row => row.kind === 'review')) return 'review'
        if (rows.some(row => row.kind === 'excepted')) return 'excepted'
        if (saved === 'not_applicable') return 'not_applicable'
        if (rows.some(row => row.kind === 'secure') || positive(own(counts, 'secure'))) return 'secure'
        if (positive(own(counts, 'not_applicable'))) return 'not_applicable'
        return countedStatus(own(data, 'checked_items'), collection.verified, saved)
    }

    function countedStatus(checked, verified, status) {
        if (positive(checked)) return verified || status === 'evaluated' ? 'secure' : 'unverified'
        return checked === 0 && verified ? 'not_applicable' : 'unverified'
    }

    function findingModel(rule, data, collection) {
        const {rows, cards} = findingItems(data)
        const counts = own(own(data, 'evaluation_summary'), 'counts')
        const level = word(own(data, 'level'))
        const flagged = rows.some(row => row.kind === 'flagged' && text(row.path)) || positive(own(data, 'flagged_items'))
        const model = {rule, data, rows, cards, counts, level, flagged, title: own(data, 'description') ?? rule,
            severity: own(data, 'severity_assigned') ?? own(data, 'severity') ?? own(data, 'level'),
            complete: completeness(data, rows, counts, collection), gaps: collection.gaps,
            coverage: collection.coverage, collection: collection.summary, collectionStatus: collection.overall}
        return {...model, status: statusOf(model, collection)}
    }

    function findingModels(results, service) {
        const collection = collectionFor(results, service)
        const findings = own(own(own(results, 'services'), service), 'findings')
        return record(findings) ? Object.entries(findings).map(([rule, data]) => findingModel(rule, data, collection)) : []
    }

    function searchText(...values) {
        return values.map(value => typeof value === 'object' && value !== null ? JSON.stringify(value) : String(value ?? ''))
            .join(' ').toLowerCase()
    }

    function filterFindings(models, {query, status, severity} = {}) {
        const term = String(query ?? '').trim().toLowerCase()
        return models.filter(model => (!status || model.status === status) &&
            (!severity || (severity === 'good' ? model.status === 'secure' : model.level === severity || word(model.severity) === severity)) &&
            (!term || searchText(model.rule, model.data).includes(term)))
    }

    Object.assign(Piarun.findingData, {collectionFor, searchText, word})
    Object.assign(Piarun, {findingAddress, findingModels, filterFindings})
}
