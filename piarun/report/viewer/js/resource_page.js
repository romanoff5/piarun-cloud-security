'use strict'
/* The page of a resource type: the list of names on the left, the resources on the right. The address can name all of them, those
 * of one place, or a single one. */
globalThis.Piarun ??= {}
{
    const {addressOf, declarationOf, element, groupsOf, note, partPath, resourceSections, resourceSource, shownValue, singleGroup,
        valueAt, withOthers} = Piarun

    const NOTHING = 'The report has no details for this page.'
    const GAPS = 'The scan could not read everything of this service, so resources can be missing here. ' +
        '"Execution Details" has the reasons.'
    const NO_LIST_GAP = 'RuleEvidenceUnknown'  // The reason of a rule without an answer. Lists of resources have others.
    const gapNote = () => note('Not read completely', 'unread')

    /** Whether the scan may have missed resources of a type, in one Region or anywhere. An empty list is an answer of the cloud only
     *  if it did not: a list that nobody could read is empty in the results as well. */
    function hasGap(type, {collection_status: status}, region) {
        const issues = Array.isArray(status?.issues) ? status.issues : []
        return issues.some(issue => issue?.scope === type.split('.')[1] && issue.reason_code !== NO_LIST_GAP &&
            (region === undefined || issue.region === undefined || issue.region === region))
    }

    const nothingHere = (type, results) => [
        element('p', {}, NOTHING), hasGap(type, results) ? element('p', {}, gapNote(), ` ${GAPS}`) : null]

    const nameOf = ({fields, places, key}, {name, place, single}) =>
        shownValue(single ?? (place === undefined ? valueAt(fields, name) : new Map(places).get(place) ?? key))

    /** Every address of a place: with the names of all its places, or only with the first ones. */
    const pathsOf = (type, {places}) => places.map((_, number) => partPath(type, places.slice(0, number + 1).map(([, name]) => name)))

    function hideButton(place, parts) {
        const button = element('button', {type: 'button', class: 'hide-group', title: 'Hide group', 'aria-label': `Hide group ${place}`})
        button.addEventListener('click', () => parts().forEach(part => { part.hidden = true }))
        return button
    }

    const regionOf = ({places}) => places.find(([part]) => part === 'regions')?.[1]

    function resourceLinks(type, group, declaration, results) {
        if (group.resources === null) return note('Not in the results')
        if (!group.resources.length && hasGap(type, results, regionOf(group))) return gapNote()
        return element('ul', {}, ...group.resources.map(resource => element(
            'li', {}, element('a', {href: resource.href}, nameOf(resource, declaration)))))
    }

    /** The places below the first one, such as VPCs, with their resources. */
    function placeLinks(type, group, declaration, results) {
        const names = pathsOf(type, group).slice(1).map((path, number) => element(
            'a', {class: 'resource-place', href: addressOf(path)}, group.places[number + 1][1]))
        return element('div', {class: 'resource-links'}, ...names, resourceLinks(type, group, declaration, results))
    }

    /** One panel for each Region, or a single one if the type has no places. */
    function listPanels(type, groups, {declaration, results, partsOf}) {
        const byPlace = Map.groupBy(groups, ({places}) => places[0]?.[1] ?? null)
        return [...byPlace].map(([place, members]) => {
            const panel = element('div', {class: 'panel resource-group'}, place === null ? null : element(
                'div', {class: 'resource-group-name'}, element('a', {href: addressOf(pathsOf(type, members[0])[0])}, place),
                hideButton(place, () => [panel, ...partsOf(place)])), ...members.map(group => placeLinks(type, group, declaration, results)))
            return panel
        })
    }

    function resourcePanel(resource, declaration, context) {
        return element('article', {class: 'panel resource'}, element('h3', {class: 'resource-name'}, nameOf(resource, declaration)),
            ...resourceSections(resource, declaration, context))
    }

    /** The resources that the address names. An error if there is no such place. */
    function chosen(path, type, groups) {
        const all = groups.flatMap(({resources}) => resources ?? [])
        if (path === type) return all
        const single = all.filter(resource => resource.path === path)
        if (single.length) return single
        const places = groups.filter(group => pathsOf(type, group).some(names => names.join('.') === path))
        if (places.length || path.endsWith('.view')) return places.flatMap(({resources}) => resources ?? [])
        throw new Error('The report has nothing to show here.')
    }

    /** Draw the page with this path into an empty element. type: the path of the resource type. Gives the resources on it. */
    async function drawResources({path, type}, place, results) {
        const declaration = declarationOf(results.provider_code, type)
        place.append(element('p', {role: 'status'}, 'Loading the pages…'))  // The report server needs a moment.
        const {results: stored} = document.documentElement.dataset
        const source = resourceSource(results, stored)
        const groups = await (declaration.single === undefined ? groupsOf : singleGroup)(type, source)
        const context = {rules: declaration.unread, ...await withOthers(results, declaration, groups, stored)}
        const panels = new Map(chosen(path, type, groups).map(resource => [resource, resourcePanel(resource, declaration, context)]))
        const partsOf = name => [...panels].filter(([{places}]) => [...places.values()][0] === name).map(([, panel]) => panel)
        const lists = listPanels(type, groups, {declaration, results, partsOf})
        const all = element('a', {href: addressOf(type.split('.'))}, 'Show all')
        all.addEventListener('click', () => [...lists, ...panels.values()].forEach(part => { part.hidden = false }))
        const number = groups.reduce((sum, {resources}) => sum + (resources?.length ?? 0), 0)
        place.replaceChildren(element('div', {class: 'resource-page'}, element('nav', {class: 'resource-list', 'aria-label': 'Resources'}, element(
            'div', {class: 'panel resource-all'}, all, element('span', {class: 'badge'}, String(number))), ...lists), element(
            'div', {class: 'resource-details'}, ...(panels.size ? panels.values() : nothingHere(type, results)))))
        return [...panels.keys()]
    }

    Object.assign(Piarun, {drawResources, resourceName: nameOf})
}
