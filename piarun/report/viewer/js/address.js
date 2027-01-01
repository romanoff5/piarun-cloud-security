'use strict'
/* The part of the address behind "#": which page it names, and whether the report has it. */
globalThis.Piarun ??= {}
{
    const {pagesOf, serviceName, words} = Piarun

    const escaped = text => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

    /** "id" in a path stands for any name, also one with dots. Behind the path can be the name of one resource. */
    const pattern = path => new RegExp(`^${path.split('.').map(part => part === 'id' ? '.+' : escaped(part)).join('\\.')}(\\..+)?$`, 's')

    function decoded(text) {
        try {
            return decodeURIComponent(text)
        } catch {
            return text  // A name with a percent sign that nobody encoded.
        }
    }

    const wasRead = (results, service) => service === null || Object.hasOwn(results.services, service)

    function findingsPage(results, path, service) {
        return {kind: 'findings', path, service, title: `${serviceName(service)} Dashboard`}
    }

    /** The resources of a finding, or of a display filter. list: findings or filters; earlier reports can lack the filters. */
    function itemsPage(results, path, {service, list, name}) {
        const entries = results.services[service]?.[list] ?? {}
        if (wasRead(results, service) && !Object.hasOwn(entries, name)) return null
        return {kind: 'items', path, service, title: String(entries[name]?.description ?? name)}
    }

    const isService = (results, service) => wasRead(results, service) || pagesOf(results).some(page => page.service === service)

    /** Some pages are in no list, for example an analysis of IAM. Whether there is such a page shows when it is drawn. */
    function unlistedPage(results, path) {
        const [, service, name] = path.match(/^services\.([^.]+)\.(?!(?:findings|filters)(?:\.|$))(?:.+\.)?([^.]+)$/s) ?? []
        if (!service || !isService(results, service)) return null
        return {kind: 'unlisted', path, service, title: `${serviceName(service)} ${words(name)}`}
    }

    function resourcesPage(results, path) {
        const found = pagesOf(results).filter(page => pattern(page.path).test(path))
            .sort((a, b) => b.path.length - a.path.length)[0]
        if (!found) return unlistedPage(results, path)
        const title = `${found.service ? serviceName(found.owner) : words(found.owner)} ${words(found.path.split('.').at(-1))}`
        return {kind: 'resources', path, service: found.service, title, type: found.path}
    }

    function known(results, path) {
        const {service, list, name} = path.match(
            /^services\.(?<service>[^.]+)\.(?:(?<list>findings|filters)\.(?<name>.+)\.items|findings)$/s)?.groups ?? {}
        if (!service) return resourcesPage(results, path)
        if (!isService(results, service)) return null
        return name ? itemsPage(results, path, {service, list, name}) : findingsPage(results, path, service)
    }

    /** kind: dashboard, findings, items, resources, unlisted (perhaps a page), unread (the scan did not read this service) or
     * unknown (no such page). type: of the resources, as it is in the list of contents. */
    function readAddress(hash, results) {
        const path = decoded(hash.replace(/^#/, ''))
        if (path === '') return {kind: 'dashboard', path, service: null, title: 'Dashboard'}
        const page = known(results, path)
        if (!page) return {kind: 'unknown', path, service: null, title: 'Page not found'}
        return wasRead(results, page.service) ? page : {...page, kind: 'unread'}
    }

    Object.assign(Piarun, {readAddress})
}
