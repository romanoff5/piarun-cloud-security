'use strict'
/* What the sidebar offers: groups, their services, and the pages of each. */
globalThis.Piarun ??= {}
{
    const {isObject, serviceName, summaryName, words} = Piarun

    const SUMMARIES = 'summaries'
    const entries = value => isObject(value) ? Object.entries(value).filter(([, entry]) => isObject(entry)) : []
    const summaries = value => entries(value).map(([key, {path}]) => ({name: summaryName(key), path}))

    /** count: number of resources, or null if the scan did not read this type. */
    const resourceTypes = value => entries(value).filter(([, entry]) => !entry.hidden).map(([key, entry]) => (
        {name: words(key), path: entry.path, count: Number.isInteger(entry.count) ? entry.count : null}))

    const service = (key, parts) => ({
        key, name: serviceName(key), findings: `services.${key}.findings`, summaries: summaries(parts.summaries),
        resources: resourceTypes(parts.resources)})

    const navigationOf = results => entries(results.metadata).map(([key, group]) => ({
        key, name: words(key), summaries: summaries(group[SUMMARIES]),
        services: entries(group).filter(([name]) => name !== SUMMARIES).map(([name, parts]) => service(name, parts))}))

    /** Every page of resources and summaries with the service or group that it belongs to, also the hidden ones. */
    const pagesOf = results => entries(results.metadata).flatMap(([key, group]) => [
        ...entries(group[SUMMARIES]).map(([, {path}]) => ({path, owner: key, service: null})),
        ...entries(group).filter(([name]) => name !== SUMMARIES).flatMap(([name, parts]) => [
            ...entries(parts.summaries), ...entries(parts.resources)].map(([, {path}]) => ({path, owner: name, service: name})))])

    Object.assign(Piarun, {navigationOf, pagesOf})
}
