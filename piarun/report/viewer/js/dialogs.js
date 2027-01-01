'use strict'
/* Dialogs. The browser keeps the focus inside, closes with Escape and blocks the page behind. */
globalThis.Piarun ??= {}
{
    const {closeMenus, element} = Piarun

    let number = 0

    function header(id, name, extra, dialog) {
        const close = element('button', {type: 'button', class: 'close', 'aria-label': 'Close'}, '×')
        close.addEventListener('click', () => dialog.close())
        return element('div', {class: 'modal-header'}, element(
            'div', {class: 'modal-title'}, element('h2', {id}, name), ...extra), close)
    }

    /** Open a dialog over the page. extra: elements beside the name. wide: for tables. The focus returns to where it was. */
    function openDialog(name, content, {extra = [], wide = false} = {}) {
        const before = document.querySelector('[data-menu].open') ?? document.activeElement
        const id = `dialog-${++number}`
        const dialog = element('dialog', {class: wide ? 'report-dialog wide' : 'report-dialog', 'aria-labelledby': id, tabindex: '-1'})
        dialog.append(element('div', {class: 'modal-content'}, header(id, name, extra, dialog), element('div', {class: 'modal-body'}, content)))
        dialog.addEventListener('click', event => event.target === dialog && dialog.close())
        dialog.addEventListener('close', () => {
            dialog.remove()
            before?.focus?.()
        })
        closeMenus()
        document.body.append(dialog)
        dialog.showModal()
        dialog.focus()
        return dialog
    }

    Object.assign(Piarun, {openDialog})
}
