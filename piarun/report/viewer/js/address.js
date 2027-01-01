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

    function itemsPage(results, path, service, rule) {
        const findings = results.services[service]?.findings ?? {}
        if (wasRead(results, service) && !Object.hasOwn(findings, rule)) return null
        return {kind: 'items', path, service, title: String(findings[rule]?.description ?? rule)}
    }

    function resourcesPage(results, path) {
        const found = pagesOf(results).filter(page => pattern(page.path).test(path))
            .sort((a, b) => b.path.length - a.path.length)[0]
        if (!found) return null
        const title = `${found.service ? serviceName(found.owner) : words(found.owner)} ${words(found.path.split('.').at(-1))}`
        return {kind: 'resources', path, service: found.service, title}
    }

    function known(results, path) {
        const [, service, rule] = path.match(/^services\.([^.]+)\.findings(?:\.(.+)\.items)?$/s) ?? []
        if (!service) return resourcesPage(results, path)
        const exists = wasRead(results, service) || pagesOf(results).some(page => page.service === service)
        if (!exists) return null
        return rule ? itemsPage(results, path, service, rule) : findingsPage(results, path, service)
    }

    /** kind: dashboard, findings, items, resources, unread (the scan did not read this service) or unknown (no such page). */
    function readAddress(hash, results) {
        const path = decoded(hash.replace(/^#/, ''))
        if (path === '') return {kind: 'dashboard', path, service: null, title: 'Dashboard'}
        const page = known(results, path)
        if (!page) return {kind: 'unknown', path, service: null, title: 'Page not found'}
        return wasRead(results, page.service) ? page : {...page, kind: 'unread'}
    }

    Object.assign(Piarun, {readAddress})
}
