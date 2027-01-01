'use strict'
/* Install the opt-in finding pages and delegate unrelated addresses to the established page driver. */
globalThis.Piarun ??= {}
{
    const {fieldList, make, valueOf} = Piarun.findingData
    const ATTACK_PATHS = 'services.iam.attack_paths_p5d'
    const RELATIONSHIPS = 'services.iam.relationship_graph'
    const VIEW = 'finding_view', FORMER = 'former'
    const flags = new WeakSet()

    const formerView = () => new URLSearchParams(globalThis.location?.search).get(VIEW) === FORMER

    function formerViewButton() {
        const button = make('button', {type: 'button'}, 'Open former finding view and exports')
        button.addEventListener('click', () => {
            const url = new URL(location.href)
            url.searchParams.set(VIEW, FORMER)
            location.assign(url.href)
        })
        return button
    }

    async function readSnapshot(path, results, stored) {
        try {
            return {saved: await Piarun.resourceSource(results, stored).list(path.split('.'))}
        } catch (error) {
            return {error}
        }
    }

    function showSnapshot(path, element, {saved, error}) {
        const title = path === ATTACK_PATHS ? 'Saved attack path candidates' : 'Saved relationships'
        const page = make('div', {class: 'finding-preview'}, make('h2', {}, title))
        if (error) page.append(make('p', {}, Piarun.note('Saved data could not be read.', 'unread'), ' ', valueOf(error.message)))
        else if (saved === undefined) page.append(make('p', {}, Piarun.note('This report contains no saved data for this page.')))
        else page.append(fieldList(saved, ['status', 'collection', 'limitations', 'candidates', 'paths', 'nodes_count', 'edges_count']))
        element.append(page)
        return {filters: [], savable: false}
    }

    const liveContext = () => ({results: runResults, stored: document.documentElement.dataset.results})

    function showLegacy(session, path, element) {
        if (!session.driver?.show) throw new Error('This report has no page for this address.')
        session.current = 'legacy'
        return session.driver.show(path, element)
    }

    function showFinding(session, path, element) {
        if (session.driver?.show && formerView()) return showLegacy(session, path, element)
        session.current = 'preview'
        if (!session.filters.has(path)) session.filters.set(path, {})
        const {results, stored} = session.context()
        return Piarun.drawFindingPage(path, element, results, stored, session.filters.get(path))
    }

    async function showGraph(session, path, element, request) {
        session.current = 'preview'
        const {results, stored} = session.context(), snapshot = await readSnapshot(path, results, stored)
        if (session.active !== request) return {}
        if (path === RELATIONSHIPS && snapshot.saved === undefined && !snapshot.error && session.driver?.show) {
            return showLegacy(session, path, element)
        }
        return showSnapshot(path, element, snapshot)
    }

    function show(session, path, element) {
        const request = Symbol()
        session.active = request
        if (Piarun.findingAddress(path)) return showFinding(session, path, element)
        if ([ATTACK_PATHS, RELATIONSHIPS].includes(path)) return showGraph(session, path, element, request)
        return showLegacy(session, path, element)
    }

    function leave(session) {
        const previous = session.current
        session.current = undefined
        session.active = undefined
        if (previous === 'legacy') return session.driver?.leave?.()
    }

    function installFindingPages(driver = Piarun.pages, context = liveContext) {
        if (driver && flags.has(driver)) return driver
        const session = {driver, context, filters: new Map()}
        const preview = {
            show: (path, element) => show(session, path, element), leave: () => leave(session),
            save: (path, format) => session.current === 'legacy' ? driver?.save?.(path, format) : undefined,
            theme: dark => driver?.theme?.(dark),
        }
        flags.add(preview)
        Piarun.pages = preview
        return preview
    }

    Object.assign(Piarun, {installFindingPages})
    Piarun.findingData.formerViewButton = formerViewButton
    installFindingPages()
}
