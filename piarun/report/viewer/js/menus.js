'use strict'
/* The menus "Filters" and "Settings". A button with data-menu opens the list with that id. */
globalThis.Piarun ??= {}
{
    const {byId, element} = Piarun

    const listOf = button => byId(button.dataset.menu)
    const buttons = () => [...document.querySelectorAll('[data-menu]')]
    const itemsOf = list => [...list.querySelectorAll('a, button, input')]
    const openButton = () => buttons().find(button => button.getAttribute('aria-expanded') === 'true')

    function setOpen(button, open) {
        button.setAttribute('aria-expanded', String(open))
        button.classList.toggle('open', open)
        listOf(button).classList.toggle('show', open)
    }

    function closeMenus() {
        for (const button of buttons()) setOpen(button, false)
    }

    /** Move the focus by one entry, from the end to the start again. From the button: to the first or the last one. */
    function moveFocus(list, step) {
        const items = itemsOf(list), now = items.indexOf(document.activeElement)
        const next = now < 0 ? (step > 0 ? 0 : items.length - 1) : (now + step + items.length) % items.length
        items[next]?.focus()
    }

    function onKey(event) {
        const button = openButton()
        if (!button) return
        if (event.key === 'Escape') {
            closeMenus()
            button.focus()
        } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
            moveFocus(listOf(button), event.key === 'ArrowDown' ? 1 : -1)
            event.preventDefault()  // Otherwise the page scrolls as well.
        }
    }

    function onClick(event) {
        const button = event.target.closest('[data-menu]')
        const inside = event.target.closest('.dropdown-menu')
        if (inside && !event.target.closest('[data-closes]')) return  // A switch is used more than once.
        const open = button !== null && button.getAttribute('aria-expanded') !== 'true'
        closeMenus()
        if (open) setOpen(button, true)
    }

    /** An entry that does something and closes the menu. */
    const menuEntry = (name, action) => {
        const entry = element('button', {type: 'button', class: 'dropdown-item', 'data-closes': ''}, name)
        entry.addEventListener('click', action)
        return element('li', {}, entry)
    }

    /** A switch in the menu. change gets the new value. */
    function menuSwitch(name, id, on, change) {
        const box = element('input', {type: 'checkbox', id})
        box.checked = on
        box.addEventListener('change', () => change(box.checked))
        return element('li', {class: 'menu-setting'}, element('label', {for: id}, name), element(
            'span', {class: 'switch'}, box, element('span', {class: 'slider', 'aria-hidden': 'true'})))
    }

    /** The filters of the open page. Without any, the menu says so. */
    function showFilters(filters) {
        byId('filters-menu').replaceChildren(...(filters.length
            ? filters.map(filter => element('li', {}, filter)) : [element('li', {class: 'menu-empty'}, 'No filters for this page')]))
    }

    function startMenus() {
        document.addEventListener('click', onClick)
        document.addEventListener('keydown', onKey)
    }

    Object.assign(Piarun, {closeMenus, menuEntry, menuSwitch, showFilters, startMenus})
}
