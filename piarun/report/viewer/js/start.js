'use strict'
/* Loads the results, builds the frame, and shows the page that the address names. */
globalThis.Piarun ??= {}
{
    const {about, byId, dashboard, drawPage, element, fillSettings, fillSidebar, leavePage, loadResults, markPage, navigationOf, onTheme,
        openDialog, readAddress, savePage, serviceName, showFilters, startMenus, tellTheme} = Piarun

    const PRODUCT = 'Piarun Cloud Security report'
    const DRAWN_HERE = new Set(['dashboard', 'unread', 'unknown'])
    let results, open = null, turn = 0, accountEverywhere = false

    const reason = error => String(error?.message ?? error)
    const paragraphs = texts => texts.map(text => element('p', {}, text))
    const notice = (...texts) => element('div', {class: 'panel page-notice', role: 'alert'}, ...paragraphs(texts))
    const setContent = (...content) => byId('report-page').replaceChildren(...content)

    function showAccount() {
        byId('report-account').hidden = !accountEverywhere && open?.kind !== 'dashboard'
    }

    function showHeader({title, path}) {
        byId('report-title').textContent = title
        document.title = `${title} · ${PRODUCT}`
        byId('page-files').hidden = true  // Until the page says that it can be saved.
        markPage(path)
        showAccount()
    }

    const noSuchPage = (page, ...more) => notice('This report has no such page.', `Address: ${page.path}`, ...more)

    function ownContent(page) {
        if (page.kind === 'dashboard') return dashboard(results)
        return [page.kind === 'unread'
            ? notice(`${serviceName(page.service)} was not read in this scan.`, 'So the report cannot say whether it has resources or findings.')
            : noSuchPage(page)]
    }

    async function showOtherPage(page) {
        const mine = turn, place = element('div')
        setContent(place)
        try {
            const {savable, filters} = await drawPage(page.path, place)
            if (mine !== turn) return  // The reader has gone on in the meantime.
            byId('page-files').hidden = !savable
            showFilters(filters)
        } catch (error) {
            if (mine !== turn) return
            if (page.kind === 'unlisted') showHeader({title: 'Page not found', path: page.path})
            setContent(page.kind === 'unlisted' ? noSuchPage(page, reason(error))
                : notice('This page cannot be shown.', `Address: ${page.path}`, reason(error)))
        }
    }

    function showPage() {
        turn += 1
        if (open && !DRAWN_HERE.has(open.kind)) leavePage()
        open = readAddress(location.hash, results)
        showFilters([])
        showHeader(open)
        scrollTo(0, 0)
        if (DRAWN_HERE.has(open.kind)) setContent(...ownContent(open))
        else showOtherPage(open)
    }

    async function save(format) {
        try {
            await savePage(open.path, format)
        } catch (error) {
            openDialog('File not saved', paragraphs([reason(error)]))
        }
    }

    function connectControls() {
        byId('skip-link').addEventListener('click', event => {
            event.preventDefault()  // The address is the name of the page and must stay.
            byId('report-title').focus()
        })
        for (const button of document.querySelectorAll('[data-save]')) {
            button.addEventListener('click', () => save(button.dataset.save))
        }
        onTheme(tellTheme)
        addEventListener('hashchange', showPage)
    }

    function build() {
        globalThis.runResults = results  // For scan_history.js and the old pages.
        byId('report-account').textContent = `${results.provider_name ?? results.provider_code ?? 'Unknown provider'} › ${results.account_id ?? 'unknown account'}`
        fillSidebar(navigationOf(results))
        fillSettings(results, about, on => {
            accountEverywhere = on
            showAccount()
        })
        startMenus()
        connectControls()
        showPage()
        globalThis.ScoutScanHistory.start()
    }

    loadResults().then(loaded => {
        results = loaded
        build()
    }).catch(error => setContent(notice('The report cannot be shown.', reason(error))))
}
