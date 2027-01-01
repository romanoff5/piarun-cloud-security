'use strict'
/* The list of groups, services and pages. navigation.js opens and marks the entries. */
globalThis.Piarun ??= {}
{
    const {byId, element, icon, serviceName} = Piarun

    const toggle = (name, symbol) => element(
        'button', {type: 'button', class: 'nav-entry nav-toggle', 'aria-expanded': 'false'},
        symbol, element('span', {}, name), element('span', {class: 'ui-icon ui-icon-chevron nav-chevron', 'aria-hidden': 'true'}))

    const link = (name, path, count) => element('li', {}, element(
        'a', {href: `#${path}`}, element('span', {}, name), count === undefined ? null : element('span', {class: 'nav-count'}, `(${count})`)))

    /** A type without resources has no page. One that was not read must not look like an empty one. */
    function resourceEntry({name, path, count}) {
        if (count > 0) return link(name, path, count)
        return element('li', {class: 'nav-empty'}, `${name} (${count === null ? 'not read' : 0})`)
    }

    const summaryEntries = summaries => summaries.map(({name, path}) => link(name, path))

    function serviceEntry(service) {
        const label = service.resources.length ? element('li', {class: 'nav-label'}, `${service.name} config`) : null
        return element('li', {}, toggle(service.name), element(
            'ul', {class: 'nav-links'}, link('Dashboard', service.findings), ...summaryEntries(service.summaries), label,
            ...service.resources.map(resourceEntry)))
    }

    function groupEntry(group) {
        const summaries = group.summaries.length
            ? element('li', {}, toggle('Summaries'), element('ul', {class: 'nav-links'}, ...summaryEntries(group.summaries))) : null
        return element('li', {}, toggle(group.name, icon(group.key)), element(
            'ul', {class: 'nav-services'}, summaries, ...group.services.map(serviceEntry)))
    }

    const fillSidebar = navigation => byId('nav-tree').append(...navigation.map(groupEntry))

    /** Mark the open page, its group and the path to it. */
    function markPage(path) {
        const home = byId('nav-home')
        globalThis.syncNavigation(path, home, serviceName)
        home.classList.toggle('active', path === '')
        for (const entry of byId('nav-tree').children) {
            entry.classList.toggle('active', path !== '' && entry.querySelector('[aria-current]') !== null)
        }
    }

    Object.assign(Piarun, {fillSidebar, markPage})
}
