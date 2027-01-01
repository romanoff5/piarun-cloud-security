'use strict'
/* The menu "Settings": its dialogs, the files that it saves, and its switches. */
globalThis.Piarun ??= {}
{
    const {byId, coverageTable, csv, element, icon, isDark, isObject, menuEntry, menuSwitch, navigationOf, openDialog, saveFile, serviceName,
        setDark} = Piarun

    const strong = text => element('strong', {}, text)
    const fact = (name, value, ...more) => element('p', {}, strong(`${name}:`), ` ${value}`, ...more)

    function scanTime(text) {
        const time = new Date(String(text ?? '').replace(/^(\S+) (\d\d:\d\d:\d\d)([+-]\d\d)(\d\d)$/, '$1T$2$3:$4'))
        return Number.isNaN(time.getTime()) ? String(text ?? 'unknown') : String(time)
    }

    function executionDetails(results) {
        const run = results.last_run, services = Array.isArray(results.service_list) ? results.service_list : Object.keys(results.services)
        const matrix = results.collection_status?.coverage_matrix
        openDialog('Execution Details', [
            fact('Provider', results.provider_name ?? results.provider_code ?? 'unknown'), fact('Time', scanTime(run.time)),
            fact('Services', services.join(',')), fact('Scanner version', '', element('code', {}, String(run.version ?? 'unknown'))),
            element('p', {}, strong('Using ruleset'), ' ', element('code', {}, String(run.ruleset_name ?? 'unknown')), ':'),
            element('p', {class: 'ruleset-text'}, element('em', {}, String(run.ruleset_about ?? ''))),
            ...(isObject(matrix) ? [element('hr'), ...coverageTable(matrix)] : []),
        ], {wide: true})
    }

    /** Service, type and number of everything that was found. The dialog and its file have the same rows. */
    const resourceRows = results => navigationOf(results).flatMap(group => group.services).flatMap(service => service.resources
        .filter(({count}) => count > 0).map(({name, count}) => [service.name, name, count]))

    function resourcesDetails(results) {
        const rows = resourceRows(results), names = ['Service', 'Resource', '#']
        const save = element('button', {type: 'button', class: 'btn'}, icon('download'), 'CSV')
        save.addEventListener('click', () => saveFile('findings_summary.csv', csv([names, ...rows]), 'text/csv'))
        openDialog('Resources Details', element(
            'table', {class: 'table resources-table', 'aria-label': 'Resources by type'},
            element('thead', {}, element('tr', {}, ...names.map(name => element('th', {scope: 'col'}, name)))),
            element('tbody', {}, ...rows.map(row => element('tr', {}, ...row.map(cell => element('td', {}, String(cell))))))), {extra: [save]})
    }

    function saveSummary(results) {
        const rows = Object.entries(results.services).flatMap(([key, service]) => Object.values(service.findings ?? {}).map(
            finding => [serviceName(key), finding.description, finding.flagged_items, finding.level]))
        saveFile('summary.csv', csv([['Service', 'Description', 'Affected resources', 'Risk level'], ...rows]), 'text/csv')
    }

    /** In the form that the option --exceptions reads. An empty file would say that there are no exceptions. */
    function saveExceptions() {
        const name = decodeURIComponent(location.pathname.split('/').at(-1)).replace(/\.html$/, '')
        if (!globalThis.exceptions) {
            openDialog('File not saved', element('p', {}, 'This page does not have the exceptions. They are in the folder of the report: ',
                element('code', {}, `scoutsuite-results/scoutsuite_exceptions_${name}.js`)))
            return
        }
        saveFile(`exceptions-${name}.json`, `exceptions = \n${JSON.stringify(globalThis.exceptions, null, 4)}`, 'application/json')
    }

    function fillSettings(results, about, showAccount) {
        byId('settings-menu').append(
            menuEntry('Execution Details', () => executionDetails(results)), menuEntry('Resources Details', () => resourcesDetails(results)),
            menuEntry('Export Exceptions', saveExceptions), menuEntry('Export Summary', () => saveSummary(results)),
            menuEntry('About Piarun Cloud Security', () => openDialog('About Piarun Cloud Security', about())),
            element('li', {class: 'menu-line', role: 'separator'}), menuSwitch('Dark theme', 'switch-dark', isDark(), setDark),
            menuSwitch('Account ID on all pages', 'switch-account', false, showAccount))
    }

    Object.assign(Piarun, {fillSettings, resourceRows, scanTime})
}
