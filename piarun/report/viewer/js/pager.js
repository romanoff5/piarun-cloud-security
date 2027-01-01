'use strict'
/* Long lists in pages. Only the open page is in the document. Search and counts are about the whole list. */
globalThis.Piarun ??= {}
{
    const {element} = Piarun

    const PAGE_SIZE = 100
    const shown = new Intl.NumberFormat('en-US')

    const lastPage = total => Math.max(0, Math.ceil(total / PAGE_SIZE) - 1)

    /** The items of one page. A number behind the end gives the last page. */
    function pageOf(items, number) {
        const page = Math.min(Math.max(0, number), lastPage(items.length)), start = page * PAGE_SIZE
        return {page, start, total: items.length, items: items.slice(start, start + PAGE_SIZE)}
    }

    const pageWith = (items, item) => Math.floor(Math.max(0, items.indexOf(item)) / PAGE_SIZE)

    /** Everything that a value says, for a search in all of it. Names of fields belong to it. */
    function searchText(...values) {
        const texts = [], open = [...values]
        while (open.length) {
            const value = open.pop()
            if (Array.isArray(value)) for (const entry of value) open.push(entry)
            else if (value !== null && typeof value === 'object') {
                for (const [name, entry] of Object.entries(value)) open.push(name, entry)
            } else if (value !== undefined) texts.push(String(value))
        }
        return texts.join('\n').toLowerCase()
    }

    /** {name of a button: the page that it opens, from the open and the last one} */
    const STEPS = {First: () => 0, Previous: page => page - 1, Next: page => page + 1, Last: (_, last) => last}

    /** Controls for the pages of a list. go: called with the number of the page that the reader wants. They stay in the document
     *  when the page changes, so the keyboard keeps its place. what: a plural noun for the names of the controls. */
    function pager(what, go) {
        const status = element('span', {role: 'status'})
        let page = 0, last = 0
        const buttons = Object.entries(STEPS).map(([text, target]) => {
            const made = element('button', {type: 'button', class: 'btn', 'aria-label': `${text} page of ${what}`}, text)
            made.addEventListener('click', () => go(target(page, last)))
            return made
        })
        const box = element('div', {class: 'pager', role: 'group', 'aria-label': `Pages of ${what}`}, status, ...buttons)
        function show({page: number, start, total, items}) {
            const focused = buttons.indexOf(document.activeElement)
            page = number
            last = lastPage(total)
            status.textContent = total ? `${shown.format(start + 1)}–${shown.format(start + items.length)} of ${shown.format(total)}` : '0 of 0'
            buttons.forEach((button, place) => { button.disabled = page === (place < 2 ? 0 : last) })
            if (buttons[focused]?.disabled) buttons.find(button => !button.disabled)?.focus()  // A disabled button gives the focus away.
        }
        return {box, show}
    }

    Object.assign(Piarun, {isLong: items => items.length > PAGE_SIZE, pageOf, pager, pageWith, searchText})
}
