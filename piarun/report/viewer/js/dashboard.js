'use strict'
/* The first page: numbers of the scan and a row for each service. */
globalThis.Piarun ??= {}
{
    const {element, icon, isObject, serviceName, serviceStatus} = Piarun

    const COLUMNS = [
        {name: 'Resources', symbol: 'compute', field: 'resources_count'}, {name: 'Rules', symbol: 'rules', field: 'rules_count'},
        {name: 'Findings', symbol: 'finding', field: 'flagged_items'}, {name: 'Checks', symbol: 'check', field: 'checked_items'}]
    const SERVICE = {name: 'Service', symbol: 'cloud'}
    const STATUS = {name: 'Status', symbol: 'security'}

    const title = ({name, symbol}) => element('span', {class: 'icon-title'}, icon(symbol), name)
    const number = value => Number.isFinite(value) ? value : 0

    const card = (column, value) => element('div', {class: 'metric'}, element('dt', {}, title(column)), element('dd', {}, String(value)))

    function row([key, details]) {
        const {look, word} = serviceStatus(details)
        return element(
            'tr', {}, element('th', {scope: 'row'}, element('span', {class: `state-icon state-${look}`, 'aria-hidden': 'true'}),
                element('a', {href: `#services.${key}.findings`}, serviceName(key))),
            ...COLUMNS.map(({field}) => element('td', {class: 'num'}, String(number(details[field])))),
            element('td', {}, element('span', {class: `badge status-${look}`}, word)))
    }

    function dashboard(results) {
        const summary = Object.entries(results.last_run.summary ?? {}).filter(([, details]) => isObject(details))
        const sum = ({field}) => summary.reduce((total, [, details]) => total + number(details[field]), 0)
        const head = element('tr', {}, element('th', {scope: 'col'}, title(SERVICE)),
            ...COLUMNS.map(column => element('th', {scope: 'col', class: 'num'}, title(column))), element('th', {scope: 'col'}, title(STATUS)))
        return [
            element('dl', {class: 'metric-grid'}, card({...SERVICE, name: 'Services'}, summary.length), ...COLUMNS.map(column => card(column, sum(column)))),
            element('div', {class: 'table-panel', id: 'last_run'}, element(
                'table', {class: 'report-table', 'aria-label': 'Results by service'}, element('thead', {}, head), element('tbody', {}, ...summary.map(row))))]
    }

    Object.assign(Piarun, {dashboard})
}
