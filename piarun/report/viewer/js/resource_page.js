'use strict'
/* The page of a resource type: the list of names on the left, the resources on the right. The address can name all of them, those
 * of one place, or a single one. Long lists come in pages with a search in all resources. */
globalThis.Piarun ??= {}
{
    const {declarationOf, element, gapNote, groupsOf, hasGap, pathsOf, resourceName, resourceSections, resourceSource, resourceView,
        singleGroup, withOthers} = Piarun

    const NOTHING = 'The report has no details for this page.'
    const GAPS = 'The scan could not read everything of this service, so resources can be missing here. ' +
        '"Execution Details" has the reasons.'

    const nothingHere = (type, results) => [
        element('p', {}, NOTHING), ...hasGap(type, results) ? [element('p', {}, gapNote(), ` ${GAPS}`)] : []]

    const resourcesOf = groups => groups.flatMap(({resources}) => resources ?? [])

    /** The resources that the address names. An error if there is no such place. */
    function chosen(path, type, groups) {
        const all = resourcesOf(groups)
        if (path === type) return all
        const single = all.filter(resource => resource.path === path)
        if (single.length) return single
        const places = groups.filter(group => pathsOf(type, group).some(names => names.join('.') === path))
        if (places.length || path.endsWith('.view')) return resourcesOf(places)
        throw new Error('The report has nothing to show here.')
    }

    /** Draw the page with this path into an empty element. type: the path of the resource type. Gives the resources that the address
     *  names, also those on other pages. */
    async function drawResources({path, type}, place, results) {
        const declaration = declarationOf(results.provider_code, type)
        place.append(element('p', {role: 'status'}, 'Loading the pages…'))  // The report server needs a moment.
        const {results: stored} = document.documentElement.dataset
        const groups = await (declaration.single === undefined ? groupsOf : singleGroup)(type, resourceSource(results, stored))
        const context = {rules: declaration.unread, ...await withOthers(results, declaration, groups, stored)}
        const shown = chosen(path, type, groups)
        const panel = resource => element('article', {class: 'panel resource'}, element(
            'h3', {class: 'resource-name'}, resourceName(resource, declaration)), ...resourceSections(resource, declaration, context))
        place.replaceChildren(resourceView(type, groups, {shown, panel, declaration, results, nothing: () => nothingHere(type, results)}))
        return shown
    }

    Object.assign(Piarun, {drawResources})
}
