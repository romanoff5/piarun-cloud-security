'use strict'
/* Shows the pages of resources and findings of the former report in the frame of piarun/report/viewer. Its contract is in
 * piarun/report/viewer/js/pages.js. The scripts of the former report draw the pages as before; they no longer listen to the
 * address, and the title, the menus and the dialogs belong to the frame.
 *
 * All pages are in one element, #old-pages. It is in the page of the frame while one of them is open, and in a hidden place
 * otherwise, because the scripts draw a page once and then only show and hide its parts.
 */
globalThis.Piarun ??= {}
{
    // Pages of these names have no list of resources that could be saved.
    const NOT_SAVABLE = new Set(['findings', 'statistics', 'password_policy', 'security_policy', 'permissions', '<root_account>',
        'external_attack_surface', 'output'])

    const byId = id => document.getElementById(id)
    const pages = byId('old-pages'), hidden = byId('old-pages-hidden')
    const drawFormerly = globalThis.updateDOM
    const isStored = () => getFormat() === resultFormats.sqlite
    let open = null, dialog = null, prepared = false

    // What the former report did by itself when it was loaded, when the address changed, and around its pages.
    for (const name of ['onPageLoad', 'showPageFromHash', 'updateDOM', 'updateNavbar', 'updateTitle']) globalThis[name] = () => {}
    globalThis.onhashchange = null
    globalThis.getPathArray = () => getResourcePath(open.path).split('.')
    globalThis.showMainDashboard = () => { location.hash = '' }
    globalThis.hidePopup = () => dialog?.close()
    globalThis.showPopup = content => {
        const made = document.createElement('div'), body = document.createElement('div')
        made.innerHTML = sanitizeReportHTML(content)
        body.append(...made.querySelector('.modal-body').childNodes)
        dialog = Piarun.openDialog(made.querySelector('.modal-title')?.textContent.trim() || 'Details', body)
    }

    /** {path, group, service, section, type, columns} of every page that the results have in their list of contents. */
    function* listed() {
        for (const [group, services] of Object.entries(runResults.metadata)) {
            for (const [service, sections] of Object.entries(services)) {
                if (service === 'summaries') continue
                for (const [section, types] of Object.entries(sections)) {
                    for (const [type, {path, cols}] of Object.entries(types)) yield {path, group, service, section, type, cols}
                }
            }
        }
    }

    function prepare() {
        for (const id of ['single-column', 'filters.list']) byId(id).replaceChildren()
        loadedConfigArray.length = 0
        globalThis.exceptions ??= {}  // The report server does not hand out the file.
        if (isStored()) loadFirstPageEverywhere()
        loadConfig('services.id.filters', 0, false)  // Before the findings: loadConfig overlooks them at the first place.
        loadConfig('services.id.findings', 1, false)
        for (const {group, service, section, type, path, cols} of listed()) {
            addTemplates(group, service, section, type, path, cols)
        }
        hideFilters()
        prepared = true
    }

    const escaped = text => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

    /** Whether the address is that of a resource type, of a part of it, or of one resource. "id" stands for any name. */
    function belongsTo(path, type) {
        const names = type.split('.').map(part => part === 'id' ? '.+' : escaped(part)).join('\\.')
        return type !== '' && new RegExp(`^${names}(\\..+)?$`, 's').test(path)
    }

    const typeOf = path => [...listed()].map(page => page.path).filter(type => belongsTo(path, type))
        .sort((a, b) => b.length - a.length)[0]

    /** Whether there is a text that is not hidden. Stops at the first one, because a page can have thousands of hidden parts. */
    function isReadable(element) {
        const look = node => {
            if (node.nodeType === Node.TEXT_NODE) return node.data.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP
            return node.hidden || node.style?.display === 'none' ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_SKIP
        }
        return document.createTreeWalker(element, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, look).nextNode() !== null
    }

    function draw(path) {
        const type = typeOf(path), address = text => '#' + encodeURIComponent(text)
        // The scripts take a page for a part of the one before if its address begins in the same way: VPCs, then their subnets.
        const isOther = type !== typeOf(currentResourcePath)
        if (isOther) currentResourcePath = ''
        // They know one Region or one resource only after the page of its type.
        if (isOther && type && type !== path) drawFormerly(address(type))
        drawFormerly(address(path))
        showFilters(type ?? getResourcePath(path))
    }

    /** Draw the page. Returns what went wrong, or null. */
    function problemOf(path) {
        try {
            draw(path)
            return null
        } catch (error) {
            return error
        }
    }

    /** Never leave a place empty without a word: a list without details says so, and a page without both is an error. */
    function drawOrSay(path) {
        let problem = problemOf(path)
        if (problem) {
            hideAll()  // Otherwise parts of the page before could look like parts of this one.
            problem = problemOf(path)
        }
        const complete = ['single-column', 'double-column-right'].some(id => isReadable(byId(id)))
        byId('old-pages-note').hidden = complete
        byId('old-pages-note').textContent = isStored()
            ? 'This part of the list has nothing for this page. "Back" and "Next" load other parts.'
            : 'The report has no details for this page.'
        if (complete ? problem : !isReadable(byId('double-column-left'))) {
            throw problem ?? new Error('The report has nothing to show here.')
        }
    }

    const filtersShown = () => [...byId('filters.list').children].filter(entry => entry.style.display !== 'none').map(entry => {
        const link = entry.querySelector('a').cloneNode(true)
        link.dataset.closes = ''  // A click closes the menu.
        return link
    })

    async function show(path, element) {
        const mine = open = {path}
        if (!prepared) {
            element.textContent = 'Loading the pages…'
            await new Promise(done => setTimeout(done))  // The browser shows the text before the work starts.
            if (open !== mine) return undefined
            prepare()
        }
        element.replaceChildren(pages)
        drawOrSay(path)
        return {savable: !NOT_SAVABLE.has(path.split('.').at(-1)), filters: filtersShown()}
    }

    function leave() {
        open = null
        dialog?.close()
        hidden.append(pages)
        hideFilters()  // The next list of findings starts with all of them.
    }

    /** The colours of Bootstrap, which the pages are made with, are in a file for each theme. */
    function theme(dark) {
        const sheet = document.querySelector('link[href^="inc-bootstrap/css/bootstrap-"]')
        sheet.href = `inc-bootstrap/css/bootstrap-${dark ? 'dark' : 'light'}.min.css`
    }

    byId('paging_buttons').addEventListener('click', event => {
        const button = event.target.closest('button')
        if (button) loadPage(getPathArray(), button.id === 'page_forward' ? 1 : -1)
    })
    // The theme of the reader is known when the scripts of the frame have run.
    document.addEventListener('DOMContentLoaded', () => theme(document.documentElement.dataset.theme !== 'light'))

    Piarun.pages = {show, leave, theme, save: (path, format) => Piarun.saveOldPage(path, format, isStored())}
}
