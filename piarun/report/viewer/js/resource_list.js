'use strict'
/* The list of names on the left of a resource page: a panel for each Region with its places, such as VPCs, and links to the resources. */
globalThis.Piarun ??= {}
{
    const {addressOf, element, note, partPath, shownValue, valueAt} = Piarun

    const NO_LIST_GAP = 'RuleEvidenceUnknown'  // The reason of a rule without an answer. Lists of resources have others.
    const gapNote = () => note('Not read completely', 'unread')

    /** Whether the scan may have missed resources of a type, in one Region or anywhere. An empty list is an answer of the cloud only
     *  if it did not: a list that nobody could read is empty in the results as well. */
    function hasGap(type, {collection_status: status}, region) {
        const issues = Array.isArray(status?.issues) ? status.issues : []
        return issues.some(issue => issue?.scope === type.split('.')[1] && issue.reason_code !== NO_LIST_GAP &&
            (region === undefined || issue.region === undefined || issue.region === region))
    }

    const resourceName = ({fields, places, key}, {name, place, single}) =>
        shownValue(single ?? (place === undefined ? valueAt(fields, name) : new Map(places).get(place) ?? key))

    /** Every address of a place: with the names of all its places, or only with the first ones. */
    const pathsOf = (type, {places}) => places.map((_, number) => partPath(type, places.slice(0, number + 1).map(([, name]) => name)))

    function hideButton(place, hide) {
        const button = element('button', {type: 'button', class: 'hide-group', title: 'Hide group', 'aria-label': `Hide group ${place}`})
        button.addEventListener('click', () => hide(place))
        return button
    }

    const regionOf = ({places}) => places.find(([part]) => part === 'regions')?.[1]

    /** What a place has on the open page, and how many more of its resources are on others. */
    function resourceLinks(type, group, {declaration, results, found, open}) {
        if (group.resources === null) return note('Not in the results')
        if (!group.resources.length && hasGap(type, results, regionOf(group))) return gapNote()
        const wanted = group.resources.filter(resource => found.has(resource)), here = wanted.filter(resource => open.has(resource))
        const list = element('ul', {}, ...here.map(resource => element(
            'li', {}, element('a', {href: resource.href}, resourceName(resource, declaration)))))
        return here.length === wanted.length ? list : [list, note(`${wanted.length - here.length} on other pages`)]
    }

    /** The places below the first one, such as VPCs, with their resources. */
    function placeLinks(type, group, view) {
        const names = pathsOf(type, group).slice(1).map((path, number) => element(
            'a', {class: 'resource-place', href: addressOf(path)}, group.places[number + 1][1]))
        return element('div', {class: 'resource-links'}, ...names, resourceLinks(type, group, view))
    }

    /** One panel for each Region, or a single one if the type has no places.
     *
     *   view    {declaration, results, hide: called with the name of a Region, found: resources that the search finds,
     *           open: those of them that are on the open page, all: whether places without a resource are in the list as well}
     */
    function listPanels(type, groups, view) {
        const wanted = view.all ? groups : groups.filter(({resources}) => resources?.some(resource => view.found.has(resource)))
        const byPlace = Map.groupBy(wanted, ({places}) => places[0]?.[1] ?? null)
        return [...byPlace].map(([place, members]) => element('div', {class: 'panel resource-group'}, place === null ? null : element(
            'div', {class: 'resource-group-name'}, element('a', {href: addressOf(pathsOf(type, members[0])[0])}, place),
            hideButton(place, view.hide)), ...members.map(group => placeLinks(type, group, view))))
    }

    Object.assign(Piarun, {gapNote, hasGap, listPanels, pathsOf, resourceName})
}
