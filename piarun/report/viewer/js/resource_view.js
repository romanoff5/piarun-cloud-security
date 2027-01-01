'use strict'
/* The two sides of a resource page, and what the reader does there: search, hide a Region, go to another page of a long list. */
globalThis.Piarun ??= {}
{
    const {addressOf, element, isLong, listPanels, pageOf, pager, pageWith, searchText} = Piarun

    const resourcesOf = groups => groups.flatMap(({resources}) => resources ?? [])
    const placeOf = ({places}) => [...places.values()][0]

    /** Which resources a search finds. The text of each one is made once. */
    function searchIn(resources) {
        const textOf = ({key, places, fields}) => searchText(key, [...places.values()], fields)
        let texts
        return query => {
            const wanted = query.trim().toLowerCase()
            if (!wanted) return resources
            texts ??= new Map(resources.map(resource => [resource, textOf(resource)]))
            return resources.filter(resource => texts.get(resource).includes(wanted))
        }
    }

    /** Puts elements where the former ones were. Their neighbours stay in the document, so a control keeps the focus. */
    function changer(box, before = null) {
        let parts = []
        return next => {
            for (const part of parts) part.remove()
            parts = next
            for (const part of next) box.insertBefore(part, before)
        }
    }

    function searchField(change) {
        const field = element('input', {type: 'search', class: 'form-control'})
        field.addEventListener('input', () => change({query: field.value, list: 0}))
        return element('label', {class: 'list-search'}, 'Search resources', field)
    }

    /** The left side: {box, put: shows these panels, show: tells the controls which page it is}. Short lists have no controls. */
    function listSide(type, all, {change, reset}) {
        const showAll = element('a', {href: addressOf(type.split('.'))}, 'Show all')
        const search = searchField(change), pages = pager('resources in the list', list => change({list}))
        showAll.addEventListener('click', () => {
            search.querySelector('input').value = ''
            reset()
        })
        const box = element('nav', {class: 'resource-list', 'aria-label': 'Resources'},
            element('div', {class: 'panel resource-all'}, showAll, element('span', {class: 'badge'}, String(all.length))),
            isLong(all) ? element('div', {class: 'panel resource-tools'}, search, pages.box) : null)
        return {box, put: changer(box), show: pages.show}
    }

    /** The right side, in the same way, with controls above and below the resources. */
    function detailSide(shown, go) {
        const turn = number => {
            go(number)
            scrollTo(0, 0)
        }
        const pages = isLong(shown) ? ['above', 'below'].map(place => pager(`resources, ${place}`, turn)) : []
        const box = element('div', {class: 'resource-details'}, ...pages.map(({box: controls}) => controls))
        return {box, put: changer(box, pages[1]?.box), show: page => pages.forEach(({show}) => show(page))}
    }

    /** What the reader sees in this state. whole: both sides have the same resources and go on together. */
    function visibleParts(state, {groups, shown, whole, find}) {
        const isVisible = resource => !state.hidden.has(placeOf(resource))
        const found = find(state.query).filter(isVisible), list = pageOf(found, state.list)
        return {
            found, list, details: whole ? list : pageOf(shown.filter(isVisible), state.details),
            places: groups.filter(({places}) => !state.hidden.has(places[0]?.[1]))}
    }

    /** The page for these groups.
     *
     *   shown      the resources that the address names
     *   panel      makes the panel of a resource
     *   nothing    makes the elements for an address without resources
     */
    function resourceView(type, groups, {shown, panel, declaration, results, nothing}) {
        const all = resourcesOf(groups), whole = shown.length === all.length, parts = {groups, shown, whole, find: searchIn(all)}
        const first = () => ({query: '', hidden: new Set(), list: shown.length ? pageWith(all, shown[0]) : 0, details: 0})
        let state = first()
        const change = values => {
            state = {...state, ...values}
            redraw()
        }
        const list = listSide(type, all, {change, reset: () => change(first())})
        const details = detailSide(shown, number => change({[whole ? 'list' : 'details']: number}))
        const hide = place => change({hidden: new Set([...state.hidden, place])})

        function redraw() {
            const {found, list: page, details: part, places} = visibleParts(state, parts)
            const view = {declaration, results, hide, found: new Set(found), open: new Set(page.items), all: !state.query.trim()}
            list.put(listPanels(type, places, view))
            list.show(page)
            details.put(part.items.length ? part.items.map(panel) : shown.length ? noMatch(state) : nothing())
            details.show(part)
        }

        redraw()
        return element('div', {class: 'resource-page'}, list.box, details.box)
    }

    /** All groups can be hidden. Then there is nothing to say. */
    const noMatch = ({query}) => query.trim() ? [element('p', {}, 'No resources match this search.')] : []

    Object.assign(Piarun, {resourceView})
}
