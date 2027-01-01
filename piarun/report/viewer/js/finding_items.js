'use strict'
/* Checked items and their saved evidence. The flagged item list aligns positionally with the saved item keys. */
globalThis.Piarun ??= {}
{
    const record = value => value !== null && typeof value === 'object' && !Array.isArray(value)
    const own = (value, key) => record(value) && Object.hasOwn(value, key) ? value[key] : undefined
    const text = value => typeof value === 'string' && value.trim() !== ''
    const pathOf = value => [own(value, 'resource_path'), own(value, 'item_path'), own(value, 'path'), value].find(text)
    const reportPath = path => !text(path) || path.startsWith('services.') ? path : `services.${path}`
    const list = value => Array.isArray(value) ? value : value === undefined ? [] : [value]
    const outcomes = new Set(['insecure', 'secure', 'unknown', 'not_applicable'])

    const ITEM_FIELDS = [
        ['items', 'flagged', 'insecure'], ['excepted_items', 'excepted', 'insecure'],
        ['undetermined_items', 'unknown', 'unknown'], ['uncertain_exceptions', 'review', undefined],
    ]

    function savedItems(data) {
        const keys = own(data, 'item_keys')
        return ITEM_FIELDS.flatMap(([field, kind, outcome]) => {
            const values = own(data, field)
            return list(values).map((value, index) => {
                const valid = Array.isArray(values) && text(value)
                return {path: pathOf(value), key: field === 'items' ? ownKey(keys, index) : own(value, 'item_key'),
                    kind: valid ? kind : 'unverified', outcome: valid ? outcome : undefined, value, observations: [], cards: []}
            })
        })
    }

    const ownKey = (keys, index) => Array.isArray(keys) ? keys[index] : undefined

    /** Walk the full resource path and then each of its dot-delimited ancestors. */
    function* ancestors(path) {
        if (!text(path)) return
        for (let end = path.length; end > 0; end = path.lastIndexOf('.', end - 1)) yield path.slice(0, end)
    }

    function indexEvidence(values, index) {
        const indexed = new Map()
        for (const value of values) {
            const path = reportPath(index(value))
            if (!indexed.has(path)) indexed.set(path, [])
            indexed.get(path).push(value)
        }
        return indexed
    }

    function match(row, index, suitable) {
        for (const path of ancestors(reportPath(row.path))) {
            const found = (index.get(path) ?? []).filter(entry => suitable(entry) &&
                (!text(own(entry, 'item_key')) || own(entry, 'item_key') === row.key))
            if (found.length) return found
        }
        return []
    }

    function observationItem(value) {
        const saved = own(value, 'outcome')
        const outcome = outcomes.has(saved) ? saved : undefined
        const kind = outcome === 'insecure' ? 'flagged' : outcome ?? 'unverified'
        return {kind, outcome, path: pathOf(value), key: own(value, 'item_key'), observations: [value], cards: []}
    }

    function addObservations(rows, values) {
        const indexed = indexEvidence(values, pathOf), shown = new Set()
        for (const row of rows) {
            row.observations = match(row, indexed, entry => outcomes.has(row.outcome) && own(entry, 'outcome') === row.outcome)
            for (const value of row.observations) shown.add(value)
        }
        for (const value of values) {
            if (!shown.has(value)) rows.push(observationItem(value))
        }
    }

    function attachCards(rows, cards) {
        const indexed = indexEvidence(cards, pathOf), shown = new Set()
        for (const row of rows) {
            row.cards = match(row, indexed, card => cardApplies(card, row))
            for (const value of row.cards) shown.add(value)
        }
        return cards.filter(card => !shown.has(card))
    }

    function cardApplies(card, row) {
        const outcome = own(card, 'outcome')
        return outcome === undefined || text(outcome) && outcome.toLowerCase().replaceAll(' ', '_').replaceAll('-', '_') === row.outcome
    }

    function findingItems(data) {
        const rows = savedItems(data)
        addObservations(rows, list(own(own(data, 'evaluation_summary'), 'observations')))
        return {rows, cards: attachCards(rows, list(own(data, 'finding_cards')))}
    }

    Piarun.findingData = {ancestors, findingItems, list, own, record, reportPath, text}
}
