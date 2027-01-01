'use strict'
/* The table of "Execution Details": what the scan read in each region, and what it did not. */
globalThis.Piarun ??= {}
{
    const {element} = Piarun

    const COLUMNS = ['Service', 'Region', 'Coverage', 'Inventory records', 'Checked', 'Unknown', 'Findings', 'API OK', 'API denied',
        'API errors', 'Skipped rules', 'Evidence interpretation']

    const list = value => Array.isArray(value) ? value : []
    const shown = value => value === undefined || value === null ? 'unknown' : String(value)
    const strong = text => element('strong', {}, text)
    const code = text => element('code', {}, text)

    function cells(row) {
        const api = row.api ?? {}
        const unscoped = row.issues_without_region ? ' (unscoped evidence gaps)' : ''
        return [
            code(shown(row.service)), code(shown(row.region)), strong(shown(row.status)), shown(row.inventory_records_observed),
            shown(row.checked_resources), shown(row.unknown_resources), shown(row.flagged_rule_items),
            `${shown(api.success)} (absent ${shown(api.absent)})`, shown(api.denied), `${shown(api.failed)} / ${shown(api.unsupported)}`,
            shown(row.skipped_checks), `${shown(row.zero_findings_interpretation)}${unscoped}`]
    }

    const separated = (codes, separator) => codes.flatMap((item, number) => number ? [separator, item] : [item])

    /** Rows below the one of the region, only if there is something to say. */
    function reasons(row) {
        const place = `${shown(row.service)} / ${shown(row.region)}`
        const denied = list(row.denied_actions), gaps = list(row.collector_gaps)
        return [
            denied.length ? [`Denied IAM actions for ${place}: `, ...separated(denied.map(code), ', ')] : null,
            gaps.length ? ['Explicit regional collector gap: ', ...separated(gaps.map(code), ', ')] : null,
            ...list(row.collection_issues).map(({status, reason_code: reason}) => [
                `Collection issue for ${place}: `, code(shown(status)), ' — ', code(shown(reason))]),
        ].filter(Boolean)
    }

    const tableRows = row => [
        element('tr', {}, ...cells(row).map(cell => element('td', {}, cell))),
        ...reasons(row).map(text => element('tr', {}, element('td', {colspan: COLUMNS.length}, ...text)))]

    /** matrix: collection_status.coverage_matrix. Only scans of AWS have one. */
    function coverageTable(matrix) {
        const rows = list(matrix.rows)
        return [
            element('h3', {}, 'AWS Evidence Completeness / Region Coverage Matrix'),
            element('p', {}, strong('Scope:'), ` ${shown(matrix.scope)}. These are observed API responses and evidence-backed rule checks. `,
                strong('Zero findings is not proof of compliance or complete coverage.'),
                ' "Checked resources" counts distinct evidence-policy paths, not all assets. Inventory counts may include multiple resource types.'),
            element('p', {}, strong('Matrix status:'), ` ${shown(matrix.status)}; `, strong('Incomplete rows:'),
                ` ${shown(matrix.incomplete_rows)} of ${matrix.rows_count ?? rows.length}`),
            element('div', {class: 'table-responsive'}, element(
                'table', {class: 'table coverage-table', 'aria-label': 'Coverage by region'},
                element('thead', {}, element('tr', {}, ...COLUMNS.map(name => element('th', {scope: 'col'}, name)))),
                element('tbody', {}, ...rows.flatMap(tableRows))))]
    }

    Object.assign(Piarun, {coverageTable})
}
