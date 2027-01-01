'use strict'
/* Draws the findings of a service and the items of a finding, and two analyses of IAM. All other pages go to the driver in Piarun.pages,
 * if the report has one. The contract is in pages.js. */
globalThis.Piarun ??= {}
{
    const {fieldList, make, valueOf} = Piarun.findingData
    const ATTACK_PATHS = 'services.iam.attack_paths_p5d'
    const RELATIONSHIPS = 'services.iam.relationship_graph'

    async function readSnapshot(path, results, stored) {
        try {
            return {saved: await Piarun.resourceSource(results, stored).list(path.split('.'))}
        } catch (error) {
            return {error}
        }
    }

    function showSnapshot(path, element, {saved, error}) {
        const title = path === ATTACK_PATHS ? 'Saved attack path candidates' : 'Saved relationships'
        const page = make('div', {class: 'finding-page'}, make('h2', {}, title))
        if (error) page.append(make('p', {}, Piarun.note('Saved data could not be read.', 'unread'), ' ', valueOf(error.message)))
        else if (saved === undefined) page.append(make('p', {}, Piarun.note('This report contains no saved data for this page.')))
        else page.append(fieldList(saved, ['status', 'collection', 'limitations', 'candidates', 'paths', 'nodes_count', 'edges_count']))
        element.append(page)
        return {filters: [], savable: false}
    }

    const liveContext = () => ({results: runResults, stored: document.documentElement.dataset.results})

    function showOther(session, path, element) {
        if (!session.driver?.show) throw new Error('This report has no page for this address.')
        session.current = 'other'
        return session.driver.show(path, element)
    }

    /** The file belongs to the page that the reader sees, also if an earlier one is drawn later. */
    async function showFinding(session, path, element, request) {
        session.current = 'finding'
        if (!session.filters.has(path)) session.filters.set(path, {})
        const {results, stored} = session.context()
        const {file, ...page} = await Piarun.drawFindingPage(path, element, results, stored, session.filters.get(path))
        if (session.active === request) session.file = file
        return page
    }

    async function showGraph(session, path, element, request) {
        session.current = 'finding'
        const {results, stored} = session.context(), snapshot = await readSnapshot(path, results, stored)
        if (session.active !== request) return {}
        if (path === RELATIONSHIPS && snapshot.saved === undefined && !snapshot.error && session.driver?.show) {
            return showOther(session, path, element)
        }
        return showSnapshot(path, element, snapshot)
    }

    function show(session, path, element) {
        const request = Symbol()
        session.active = request
        session.file = undefined
        if (Piarun.findingAddress(path)) return showFinding(session, path, element, request)
        if ([ATTACK_PATHS, RELATIONSHIPS].includes(path)) return showGraph(session, path, element, request)
        return showOther(session, path, element)
    }

    function leave(session) {
        const previous = session.current
        session.current = session.active = session.file = undefined
        if (previous === 'other') return session.driver?.leave?.()
    }

    function save(session, path, format) {
        if (session.current !== 'finding') return session.driver?.save?.(path, format)
        if (!session.file) throw new Error('This page has nothing that can be saved.')
        const {name, text, media} = session.file(format)
        return Piarun.saveFile(name, text, media)
    }

    /** Puts the pages for findings in front of a driver, once. driver: undefined if the report has no other pages. */
    function installFindingPages(driver = Piarun.pages, context = liveContext) {
        const session = {driver, context, filters: new Map()}
        Piarun.pages = {
            show: (path, element) => show(session, path, element), leave: () => leave(session),
            save: (path, format) => save(session, path, format), theme: dark => driver?.theme?.(dark),
        }
        return Piarun.pages
    }

    Object.assign(Piarun, {installFindingPages})
    installFindingPages()
}
